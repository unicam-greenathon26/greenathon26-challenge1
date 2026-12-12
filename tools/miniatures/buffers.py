"""Share byte-identical vertex and animation data in Blender's binary glTF."""
import json
import struct


def compact(file):
    """Keep every buffer view and accessor intact, including sparse morphs.

    Each distinct payload starts on a four-byte boundary. The viewer can
    still load these models with a stock glTF reader and no extra decoder.
    """
    raw = file.read_bytes()
    magic, version, size, length, kind = struct.unpack_from('<4sIII4s', raw)
    if (magic, version, size, kind) != (b'glTF', 2, len(raw), b'JSON'):
        raise ValueError(f'Unexpected glTF header in {file}')
    model = json.loads(raw[20:20+length])
    body = memoryview(raw)[28+length:]
    if (struct.unpack_from('<I4s', raw, 20+length) != (len(body), b'BIN\0')
            or len(model['buffers']) != 1 or model.get('extensionsRequired')):
        raise ValueError(f'Expected an uncompressed Blender GLB in {file}')

    offsets = {}
    output = bytearray()
    for view in model['bufferViews']:
        start = view.get('byteOffset', 0)
        data = body[start:start+view['byteLength']]
        if len(data) != view['byteLength'] or view['buffer'] != 0:
            raise ValueError(f'Invalid glTF range in {file}')
        if data not in offsets:
            offsets[data] = len(output)
            output.extend(data)
            output.extend(b'\0' * (-len(output) % 4))
        view['byteOffset'] = offsets[data]
    model['buffers'][0]['byteLength'] = len(output)
    header = json.dumps(model, separators=(',', ':')).encode()
    header += b' ' * (-len(header) % 4)
    size = 28+len(header)+len(output)
    if size < len(raw):
        file.write_bytes(struct.pack('<4sIII4s', magic, version, size, len(header), kind)
                         +header+struct.pack('<I4s', len(output), b'BIN\0')+output)
