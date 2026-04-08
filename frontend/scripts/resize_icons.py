from PIL import Image
import sys, os

def make_square(im, min_size=512, fill_color=(255, 255, 255, 0)):
    x, y = im.size
    # Ensure square canvas
    size = max(min_size, x, y)
    # If image is very rectangular, pad with transparency
    new_im = Image.new('RGBA', (size, size), fill_color)
    new_im.paste(im, (int((size - x) / 2), int((size - y) / 2)))
    return new_im

def generate_icons(source_path, dest_dir):
    try:
        im = Image.open(source_path).convert("RGBA")
        # Center in square (assuming logo is somewhat centered)
        # If user wants just the "sun", cropping might be needed.
        # But heuristic cropping is hard. We rely on generate_image for extraction.
        # If fallback, we just pad.
        im = make_square(im) 
        
        sizes = [
            ("favicon-16x16.png", (16, 16)),
            ("favicon-32x32.png", (32, 32)),
            ("apple-touch-icon.png", (180, 180)),
            ("pwa-192x192.png", (192, 192)),
            ("pwa-512x512.png", (512, 512)),
            ("logo.png", (512, 512)) # General logo
        ]
        
        if not os.path.exists(dest_dir):
            os.makedirs(dest_dir)
            
        for name, size in sizes:
            resized = im.resize(size, Image.Resampling.LANCZOS)
            out_path = os.path.join(dest_dir, name)
            resized.save(out_path)
            print(f"Generated {out_path}")
            
        # Also save .ico
        icon_path = os.path.join(dest_dir, "favicon.ico")
        im.resize((64, 64), Image.Resampling.LANCZOS).save(icon_path, format='ICO', sizes=[(64, 64)])
        print(f"Generated {icon_path}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 resize_icons.py <src> <dest_dir>")
        sys.exit(1)
    src = sys.argv[1]
    dst = sys.argv[2]
    generate_icons(src, dst)
