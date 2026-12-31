"""Compare two images of one view. The fixed browser decodes, compares and draws; no image library is needed."""
import base64
import struct
from typing import NamedTuple
import zlib

# The same build draws the same pixels. A difference of up to 2 of 255 in a channel is left to the arithmetic of another
# processor; the smallest step between two neighbouring colours of the design system is larger. One other pixel is enough.
CHANNEL_TOLERANCE = 2
LOAD = r'''const load = async data => {
        const blob = await (await fetch('data:image/png;base64,' + data)).blob()
        const image = await createImageBitmap(blob, {colorSpaceConversion: 'none', premultiplyAlpha: 'none'})
        const canvas = new OffscreenCanvas(image.width, image.height)
        const context = canvas.getContext('2d', {willReadFrequently: true})
        context.drawImage(image, 0, 0)
        return {canvas, width: image.width, height: image.height,
                pixels: context.getImageData(0, 0, image.width, image.height).data}
    }
    const text = bytes => {
        const parts = []
        for (let i = 0; i < bytes.length; i += 32768) parts.push(String.fromCharCode(...bytes.subarray(i, i + 32768)))
        return btoa(parts.join(''))
    }
'''
PIXELS = 'async data => {' + LOAD + r'''
    const {width, height, pixels} = await load(data)
    const colours = new Uint8Array(width * height * 3)
    for (let i = 0, j = 0; i < pixels.length; i += 4) for (let c = 0; c < 3; c++) colours[j++] = pixels[i + c]
    return [width, height, text(colours)]
}'''
COMPARE = 'async ([reference, now, tolerance]) => {' + LOAD + r'''
    const [a, b] = [await load(reference), await load(now)]
    const width = Math.max(a.width, b.width), height = Math.max(a.height, b.height)
    const marked = new ImageData(width, height)
    let count = 0, left = width, top = height, right = 0, bottom = 0
    for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
        const inside = x < a.width && y < a.height && x < b.width && y < b.height
        const i = (y * a.width + x) * 4, j = (y * b.width + x) * 4, k = (y * width + x) * 4
        let same = inside
        for (let c = 0; same && c < 4; c++) same = Math.abs(a.pixels[i + c] - b.pixels[j + c]) <= tolerance
        const grey = inside ? 160 + (b.pixels[j] + b.pixels[j + 1] + b.pixels[j + 2]) / 8 : 0
        marked.data.set(same ? [grey, grey, grey, 255] : [230, 0, 120, 255], k)
        if (same) continue
        count++
        left = Math.min(left, x); right = Math.max(right, x); top = Math.min(top, y); bottom = Math.max(bottom, y)
    }
    if (!count) return {count, sizes: [a.width, a.height, b.width, b.height]}
    const sheet = new OffscreenCanvas(3 * width + 40, height), context = sheet.getContext('2d')
    context.fillStyle = '#ffffff'
    context.fillRect(0, 0, sheet.width, height)
    context.drawImage(a.canvas, 0, 0)
    context.drawImage(b.canvas, width + 20, 0)
    context.putImageData(marked, 2 * width + 40, 0)
    const bytes = new Uint8Array(await (await sheet.convertToBlob({type: 'image/png'})).arrayBuffer())
    return {count, sizes: [a.width, a.height, b.width, b.height],
            box: [left, top, right - left + 1, bottom - top + 1], sheet: text(bytes)}
}'''
SIGNATURE = b'\x89PNG\r\n\x1a\n'


class Difference(NamedTuple):
    text: str
    sheet: bytes  # PNG: the reference, the image of now, and the different pixels in magenta on grey.


def _described(found):
    width, height, new_width, new_height = found['sizes']
    size = '' if (width, height) == (new_width, new_height) else f'size {new_width}x{new_height} instead of {width}x{height}, '
    left, top, wide, high = found['box']
    return f'{size}{found["count"]:,} pixels differ, all in the area {wide}x{high} at {left},{top}'


def difference(page, reference, now):
    """None if both PNG images look the same, otherwise what differs. page: any page of the fixed browser."""
    if reference == now:
        return None
    images = [base64.b64encode(image).decode() for image in (reference, now)]
    found = page.evaluate(COMPARE, [*images, CHANNEL_TOLERANCE])
    return Difference(_described(found), base64.b64decode(found['sheet'])) if found['count'] else None


def _chunk(kind, content):
    return struct.pack('>I', len(content)) + kind + content + struct.pack('>I', zlib.crc32(kind + content))


def smaller(page, image):
    """The same picture as a PNG file without row filters, which flat pages do not need. About a third smaller."""
    width, height, pixels = page.evaluate(PIXELS, base64.b64encode(image).decode())
    pixels, row = base64.b64decode(pixels), width * 3
    packed = zlib.compress(b''.join(b'\0' + pixels[i:i + row] for i in range(0, len(pixels), row)), 9)
    header = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)  # 8 bits for each of red, green and blue.
    result = SIGNATURE + _chunk(b'IHDR', header) + _chunk(b'IDAT', packed) + _chunk(b'IEND', b'')
    return min(result, image, key=len)
