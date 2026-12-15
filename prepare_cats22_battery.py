#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Apply the owner's V30 Q2805 calibration to a built S22 base DTB.

Calibration stays in private build output, never in the source tree. No
charging-controller settings or code are changed by this program.
"""

import argparse
import hashlib
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zlib


BATTERY = '/qcom,batterydata'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def u32(data, offset=0):
    return struct.unpack_from('>I', data, offset)[0]


def reservations(data):
    pos = u32(data, 16)
    result = []
    while pos + 16 <= len(data):
        entry = struct.unpack_from('>QQ', data, pos)
        result.append(entry)
        if entry == (0, 0):
            return result
        pos += 16
    raise ValueError('Invalid FDT reservation map')


def fdt_nodes(data):
    require(len(data) >= 40, 'Truncated FDT header')
    magic, total, start, strings, reserve, version, compatible, cpu, ssize, bsize = struct.unpack_from('>10I', data)
    require(magic == 0xd00dfeed and total == len(data), 'Invalid FDT length/magic')
    require(version == 17 and compatible <= 17, 'Unsupported FDT version')
    require(40 <= start < total and start + bsize <= total, 'Invalid FDT structure')
    require(40 <= strings <= total and strings + ssize <= total, 'Invalid FDT strings')
    pos, limit, stack, nodes = start, start + bsize, [], {}
    while pos + 4 <= limit:
        token = u32(data, pos)
        pos += 4
        if token == 1:
            end = data.index(b'\0', pos, limit)
            name = data[pos:end].decode('ascii')
            require('/' not in name, 'Invalid FDT node name')
            stack.append(name)
            path = '/'.join(stack) or '/'
            require(path not in nodes, 'Duplicate FDT node')
            nodes[path] = {}
            pos = (end + 4) & ~3
        elif token == 2:
            require(bool(stack), 'Unbalanced FDT nodes')
            stack.pop()
        elif token == 3:
            require(bool(stack) and pos + 8 <= limit, 'Invalid FDT property')
            size, offset = struct.unpack_from('>II', data, pos)
            pos += 8
            require(pos + size <= limit and offset < ssize, 'FDT property out of bounds')
            end = data.index(b'\0', strings + offset, strings + ssize)
            name = data[strings + offset:end].decode('ascii')
            props = nodes['/'.join(stack) or '/']
            require(name not in props, 'Duplicate FDT property')
            props[name] = data[pos:pos + size]
            pos = (pos + size + 3) & ~3
        elif token == 9:
            require(not stack and '/' in nodes, 'Unbalanced FDT')
            return nodes
        else:
            require(token == 4, 'Invalid FDT token')
    raise ValueError('Missing FDT end token')


def stock_tree(boot):
    require(len(boot) >= 1660 and boot[:8] == b'ANDROID!', 'Expected a V30 Android boot image')
    kernel, ramdisk, second = (struct.unpack_from('<I', boot, pos)[0] for pos in (8, 16, 24))
    page, version = struct.unpack_from('<II', boot, 36)
    require(version == 2 and page in (2048, 4096, 8192, 16384), 'Expected boot header v2')
    recovery = struct.unpack_from('<I', boot, 1632)[0]
    dtb_size = struct.unpack_from('<I', boot, 1648)[0]
    align = lambda size: (size + page - 1) // page * page
    start = page + sum(align(size) for size in (kernel, ramdisk, second, recovery))
    require(dtb_size > 0 and start + dtb_size <= len(boot), 'Invalid boot DTB section')
    data, pos, found = boot[start:start + dtb_size], 0, []
    while pos < len(data):
        require(pos + 8 <= len(data), 'Truncated concatenated DTB')
        size = u32(data, pos + 4)
        require(size >= 40 and pos + size <= len(data), 'Invalid concatenated DTB')
        nodes = fdt_nodes(data[pos:pos + size])
        if nodes['/'].get('qcom,msm-id') == struct.pack('>II', 386, 0):
            found.append(nodes)
        pos += size
    require(len(found) == 1, 'Expected exactly one V30 QM215 base DTB')
    return found[0]


def calibration(nodes):
    require(BATTERY in nodes, 'Missing battery-data node')
    subtree = {p: v.copy() for p, v in nodes.items() if p == BATTERY or p.startswith(BATTERY + '/')}
    children = [p for p in subtree if p.count('/') == 2]
    require(len(children) == 1, 'Expected exactly one battery profile')
    profile = children[0]
    props = subtree[profile]
    require(props.get('qcom,battery-type') == b'Q2805\0', 'V30 Q2805 profile is required')
    for key, value in [('qcom,fcc-mah', 2000), ('qcom,batt-id-kohm', 100), ('qcom,max-voltage-uv', 4350000), ('qcom,v-cutoff-uv', 3400000)]:
        require(props.get(key) == struct.pack('>I', value), 'Unexpected Q2805 ' + key)
    shapes = {'fcc-temp-lut': (None, 5), 'ibat-acc-lut': (6, 3), 'pc-temp-ocv-lut': (31, 5), 'rbatt-sf-lut': (30, 5)}
    require(set(subtree) == {BATTERY, profile} | {profile + '/qcom,' + name for name in shapes}, 'Unexpected Q2805 table nodes')
    for name, (rows, cols) in shapes.items():
        table = subtree[profile + '/qcom,' + name]
        require(len(table.get('qcom,lut-col-legend', b'')) == cols * 4, 'Invalid ' + name + ' columns')
        if rows is not None:
            require(len(table.get('qcom,lut-row-legend', b'')) == rows * 4, 'Invalid ' + name + ' rows')
        require(len(table.get('qcom,lut-data', b'')) == (rows or 1) * cols * 4, 'Invalid ' + name + ' data')
    for path, values in subtree.items():
        if path != BATTERY:
            require(not ({'phandle', 'linux,phandle'} & values.keys()), 'Profile has external node handles')
    return subtree


def dts_node(path, tree, depth=0):
    name = path.rsplit('/', 1)[-1]
    require(re.fullmatch(r'[A-Za-z0-9,._+@#-]+', name), 'Invalid DTS node name')
    lines = ['\t' * depth + name + ' {']
    for key, value in tree[path].items():
        require(re.fullmatch(r'[A-Za-z0-9,._+@#?-]+', key), 'Invalid DTS property name')
        lines.append('\t' * (depth + 1) + key + ' = [' + value.hex(' ') + '];')
    for child in tree:
        if child.rsplit('/', 1)[0] == path:
            lines.extend(dts_node(child, tree, depth + 1))
    lines.append('\t' * depth + '};')
    return lines


def prepare(stock_boot, base_dtb, dtc, output):
    require(Path(output).resolve() not in (Path(stock_boot).resolve(), Path(dtc).resolve()), 'Output must not overwrite stock boot or dtc')
    stock_data, base_data = Path(stock_boot).read_bytes(), Path(base_dtb).read_bytes()
    source = calibration(stock_tree(stock_data))
    original = fdt_nodes(base_data)
    require(original['/'].get('qcom,msm-id') == struct.pack('>II', 386, 0), 'Expected QM215 target')
    require(BATTERY in original, 'Target has no battery-data node')
    for key in ('phandle', 'linux,phandle'):
        source[BATTERY].pop(key, None)
        if key in original[BATTERY]:
            source[BATTERY][key] = original[BATTERY][key]
    expected = {p: v for p, v in original.items() if p != BATTERY and not p.startswith(BATTERY + '/')}
    expected.update(source)
    old_children = [p.rsplit('/', 1)[-1] for p in original if p.startswith(BATTERY + '/') and p.count('/') == 2]
    for name in old_children:
        require(re.fullmatch(r'[A-Za-z0-9,._+@#-]+', name), 'Invalid old profile name')
    # Preserve the surrounding tree, its symbols and phandles. Only the private
    # calibration subtree is replaced, and verify this after the dtc round trip.
    text = subprocess.check_output([str(dtc), '-q', '-I', 'dtb', '-O', 'dts', str(base_dtb)], text=True)
    addition = dts_node(BATTERY, source)
    child_start = 1 + len(source[BATTERY])
    addition[child_start:child_start] = ['\t/delete-node/ ' + name + ';' for name in old_children]
    text += '\n/ {\n' + '\n'.join(addition) + '\n};\n'
    with tempfile.TemporaryDirectory(prefix='cats22-battery-') as folder:
        dts, dtb = Path(folder)/'base.dts', Path(folder)/'base.dtb'
        dts.write_text(text)
        subprocess.run([str(dtc), '-q', '-I', 'dts', '-O', 'dtb', '-o', str(dtb), str(dts)], check=True)
        result = dtb.read_bytes()
    require(fdt_nodes(result) == expected, 'Calibration changed other DT properties')
    require(reservations(result) == reservations(base_data), 'Calibration changed memory reservations')
    require(u32(result, 28) == u32(base_data, 28), 'Calibration changed boot CPU')
    target = Path(output)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=target.name + '.', delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(result)
    try:
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    print('Q2805 calibration PASS: 2000mAh, four tables, all other DT properties preserved')
    print('Stock boot SHA256:', hashlib.sha256(stock_data).hexdigest())
    print('Calibrated DTB SHA256:', hashlib.sha256(result).hexdigest())


def synchronize_kernel(kernel_path, dtb_path, output_path):
    """Use the same Q2805 DTB for normal v2 boot and LK fastboot boot.

    Preserve the compressed executable byte for byte; the optional appended
    FDT is a separate object, not executable kernel code.
    """
    kernel = Path(kernel_path).read_bytes()
    dtb = Path(dtb_path).read_bytes()
    nodes = fdt_nodes(dtb)
    calibration(nodes)
    require(nodes['/'].get('qcom,msm-id') == struct.pack('>II', 386, 0), 'Expected QM215 target')
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    executable = decoder.decompress(kernel) + decoder.flush()
    require(decoder.eof and len(executable) >= 64 and executable[56:60] == b'ARMd', 'Expected a complete gzip ARM64 kernel')
    compressed = kernel[:len(kernel) - len(decoder.unused_data)]
    if decoder.unused_data:
        previous = fdt_nodes(decoder.unused_data)
        outside = lambda tree: {p: v for p, v in tree.items() if p != BATTERY and not p.startswith(BATTERY + '/')}
        require(outside(previous) == outside(nodes), 'Appended and header DTB differ outside battery data')
        require(reservations(decoder.unused_data) == reservations(dtb), 'Appended DTB memory reservations differ')
        require(u32(decoder.unused_data, 28) == u32(dtb, 28), 'Appended DTB boot CPU differs')
    target = Path(output_path)
    require(target.resolve() != Path(dtb_path).resolve(), 'Kernel output must not overwrite calibration DTB')
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=target.name + '.', delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(compressed + dtb)
    try:
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    print('Kernel gzip SHA256 (unchanged executable):', hashlib.sha256(compressed).hexdigest())
    print('Image.gz-dtb SHA256:', hashlib.sha256(compressed + dtb).hexdigest())
    return compressed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock-boot', required=True)
    parser.add_argument('--base-dtb', required=True)
    parser.add_argument('--dtc', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--kernel', help='Optional gzip ARM64 kernel, with or without an appended DTB')
    parser.add_argument('--kernel-output', help='Write Image.gz-dtb using the exact calibrated DTB')
    args = parser.parse_args()
    if bool(args.kernel) != bool(args.kernel_output):
        parser.error('--kernel and --kernel-output must be supplied together')
    try:
        prepare(args.stock_boot, args.base_dtb, args.dtc, args.output)
        if args.kernel:
            synchronize_kernel(args.kernel, args.output, args.kernel_output)
    except (ValueError, OSError, struct.error, zlib.error, subprocess.CalledProcessError) as error:
        parser.exit(1, 'Battery calibration failed: ' + str(error) + '\n')


if __name__ == '__main__':
    main()
