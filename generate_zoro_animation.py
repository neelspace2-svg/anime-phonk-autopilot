#!/usr/bin/env python3
"""
Render Roronoa Zoro paper-cutout animation to MP4 using FFmpeg via Python.
Uses Pillow for frame generation and FFmpeg for video composition.
"""

import subprocess
import os
import tempfile
import time
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Configuration
OUTPUT_FILE = "zoro_paper_cutout.mp4"
DURATION = 30  # seconds
FPS = 30  # frames per second
TOTAL_FRAMES = DURATION * FPS  # 900 frames
FRAME_WIDTH = 1080
FRAME_HEIGHT = 1920

# Try to find FFmpeg binary
try:
    import imageio_ffmpeg
    FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG_PATH = "ffmpeg"

# Phonk style colors - dark neon
DARK_BG = (10, 10, 20)
ACCENT_PURPLE = (180, 0, 255)
ACCENT_CYAN = (0, 255, 255)
ACCENT_GREEN = (0, 255, 100)
HOVER_RED = (200, 50, 50)
PAPER_COLOR = (245, 240, 226)
TEXT_COLOR = (139, 0, 0)  # Dark red for Zoro
SHADOW_COLOR = (0, 0, 0)
GOLD_COLOR = (255, 215, 0)


def create_background():
    """Create the base dark neon background frame."""
    img = Image.new("RGB", (FRAME_WIDTH, FRAME_HEIGHT), DARK_BG)
    
    # Draw subtle noise pattern for texture
    draw = ImageDraw.Draw(img)
    for _ in range(200):
        x = np.random.randint(0, FRAME_WIDTH)
        y = np.random.randint(0, FRAME_HEIGHT)
        size = np.random.randint(1, 3)
        color = np.random.randint(0, 30)
        draw.rectangle([x, y, x+size, y+size], fill=(color, color, color))
    
    # Add vignette
    center_x, center_y = FRAME_WIDTH // 2, FRAME_HEIGHT // 2
    x = np.arange(FRAME_WIDTH, dtype=np.float32)
    y = np.arange(FRAME_HEIGHT, dtype=np.float32)
    x_grid, y_grid = np.meshgrid(x, y)
    dist_from_center = np.sqrt((x_grid - center_x)**2 + (y_grid - center_y)**2)
    vignette_mask = 1 - np.clip(dist_from_center * 0.002, 0, 1)
    vignette_mask = vignette_mask[:, :, np.newaxis]
    img_array = np.array(img, dtype=np.float32)
    img_array = img_array * vignette_mask
    img_array = np.clip(img_array, 0, 255).astype(np.uint8)
    result_img = Image.fromarray(img_array, "RGB")
    
    return result_img


def draw_paper(img, frame_idx, total_frames):
    """Draw the paper Zoro illustration on the frame."""
    progress = frame_idx / (total_frames - 1)
    
    # Create paper container
    paper_x = (FRAME_WIDTH - 800) // 2
    paper_y = (FRAME_HEIGHT - 800) // 2
    
    # Calculate tilt based on progress (subtle animation)
    tilt = progress * 20  # Max 20deg tilt
    
    # Draw the paper with 3D effect using perspective
    # We'll draw it as a simple rectangle but with shadows for depth
    draw = ImageDraw.Draw(img)
    
    # Paper base rectangle
    paper_box = [
        paper_x, paper_y, 
        paper_x + 800, paper_y + 800
    ]
    
    # Draw paper with gradient-like effect
    # Top-left highlight
    draw.rectangle([paper_x, paper_y, paper_x + 800, paper_y + 50], fill=(*PAPER_COLOR, 255))
    # Bottom-right shadow
    draw.rectangle([paper_x, paper_y + 750, paper_x + 800, paper_y + 800], fill=(*PAPER_COLOR, 150))
    
    # Main paper area
    draw.rectangle(paper_box, fill=PAPER_COLOR)
    
    # Border
    draw.rectangle(paper_box, outline=(*TEXT_COLOR, 255), width=4)
    
    # Inner border detail
    draw.rectangle([paper_x + 4, paper_y + 4, paper_x + 796, paper_y + 796], 
                   outline=(200, 180, 160), width=1)
    
    # Zoro text
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
    except:
        font = ImageFont.load_default()
    
    text = "RORONOA ZORO"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    # Center the text
    text_x = paper_x + (800 - text_width) // 2
    text_y = paper_y + 150
    
    # Draw shadow
    draw.text((text_x + 4, text_y + 4), text, font=font, fill=SHADOW_COLOR)
    # Draw main text
    draw.text((text_x, text_y), text, font=font, fill=TEXT_COLOR)
    
    # Sword below the text
    sword_x = paper_x + (800 - 300) // 2
    sword_y = paper_y + 350
    
    # Draw sword base
    draw.rectangle([sword_x, sword_y, sword_x + 300, sword_y + 50], 
                   fill=(*ACCENT_PURPLE, 255))
    # Sword edge highlight
    draw.rectangle([sword_x, sword_y, sword_x + 300, sword_y + 5], 
                   fill=(*ACCENT_CYAN, 200))
    # Sword point
    draw.polygon([ 
        (sword_x + 150, sword_y), 
        (sword_x + 290, sword_y + 50), 
        (sword_x + 10, sword_y + 50) 
    ], fill=(*ACCENT_PURPLE, 255))
    
    # Add some decorative swirls
    for i in range(3):
        swirl_size = 100 + i * 50
        swirl_x = paper_x + 200 + i * 150
        swirl_y = paper_y + 500
        
        # Draw swirl as partial ellipse
        alpha = 50 - i * 15
        # Just draw a colored circle/ellipse for now
        draw.ellipse([swirl_x - swirl_size//2, swirl_y - swirl_size//2,
                      swirl_x + swirl_size//2, swirl_y + swirl_size//2],
                     fill=(*HOVER_RED, alpha))
    
    # Floating debris
    for i in range(5):
        size = 20 + i * 10
        debris_x = paper_x + 100 + i * 130 + np.sin(progress * 10 + i) * 50
        debris_y = paper_y + 600 + np.cos(progress * 8 + i) * 30
        
        # Make sure within bounds
        debris_x = max(50, min(FRAME_WIDTH - 50, debris_x))
        debris_y = max(50, min(FRAME_HEIGHT - 50, debris_y))
        
        # Draw debris piece
        draw.rectangle([debris_x - size//2, debris_y - size//2,
                        debris_x + size//2, debris_y + size//2],
                     fill=HOVER_RED)
    
    # Cut lines
    # Vertical cut line
    draw.line([paper_x + 400, paper_y, paper_x + 400, paper_y + 800], 
              fill=(*TEXT_COLOR, 100), width=2)
    
    # Horizontal cut line
    draw.line([paper_x, paper_y + 400, paper_x + 800, paper_y + 400], 
              fill=(*TEXT_COLOR, 100), width=2)
    
    # Add glow effect by blurring and compositing
    # Save the frame, apply blur, then composite
    img_buffer = img.copy()
    blur_img = img.filter(ImageFilter.GaussianBlur(radius=3))
    
    # Composite glow
    glow_overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_overlay)
    
    # Add outer glow to Zoro text
    bbox = draw.textbbox((0, 0), text, font=font)
    glow_draw.text((text_x - 8, text_y - 8), text, font=font, 
                   fill=(*TEXT_COLOR, 100))
    glow_draw.text((text_x + 8, text_y - 8), text, font=font, 
                   fill=(*TEXT_COLOR, 100))
    glow_draw.text((text_x - 8, text_y + 8), text, font=font, 
                   fill=(*TEXT_COLOR, 100))
    glow_draw.text((text_x + 8, text_y + 8), text, font=font, 
                   fill=(*TEXT_COLOR, 100))
    
    # Gaussian blur the glow
    glow_overlay = glow_overlay.filter(ImageFilter.GaussianBlur(radius=10))
    
    # Composite
    img_rgba = img_buffer.convert("RGBA")
    result = Image.alpha_composite(img_rgba, glow_overlay)
    result = result.convert("RGB")
    
    return np.array(result)


def generate_video(frames, output_path):
    """Create the final MP4 video from frames using FFmpeg."""
    # Write frames as temporary image sequence
    frame_dir = tempfile.mkdtemp(prefix="zoro_frames_")
    
    try:
        # Save all frames as PNGs
        print(f"Saving {len(frames)} frames to {frame_dir}...")
        for i, frame in enumerate(frames):
            frame_path = os.path.join(frame_dir, f"frame_{i:04d}.png")
            Image.fromarray(frame).save(frame_path)
        
        # Use FFmpeg to create video from image sequence
        cmd = [
            FFMPEG_PATH,
            "-y",
            "-framerate", str(FPS),
            "-i", os.path.join(frame_dir, "frame_%04d.png"),
            "-c:v", "libx264",
            "-preset", "fast",
            "-pix_fmt", "yuv420p",
            "-t", str(DURATION),
            output_path
        ]
        
        print("Creating video with FFmpeg...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"FFmpeg error: {result.stderr}")
            raise Exception("Video generation failed")
        
        print(f"✅ Video created: {output_path}")
        
    finally:
        # Cleanup
        import shutil
        shutil.rmtree(frame_dir, ignore_errors=True)


def main():
    print("Generating Roronoa Zoro paper-cutout animation...")
    print(f"Duration: {DURATION} seconds at {FPS} FPS")
    print(f"Total frames: {TOTAL_FRAMES}")
    print()
    
    frames = []
    start_time = time.time()
    
    print("Rendering frames...")
    for i in range(TOTAL_FRAMES):
        # Create background
        img = create_background()
        
        # Draw paper animation
        frame = draw_paper(img, i, TOTAL_FRAMES)
        frames.append(frame)
        
        if (i + 1) % 100 == 0:
            elapsed = time.time() - start_time
            print(f"  Frame {i+1}/{TOTAL_FRAMES} ({((i+1)/TOTAL_FRAMES)*100:.1f}%) - {elapsed:.1f}s elapsed")
    
    total_elapsed = time.time() - start_time
    print(f"\nAll {TOTAL_FRAMES} frames rendered in {total_elapsed:.1f} seconds")
    print(f"Average: {total_elapsed/TOTAL_FRAMES*1000:.1f}ms per frame")
    
    # Generate video
    print("\nCreating MP4 video...")
    generate_video(frames, OUTPUT_FILE)
    
    print("\n✅ Complete! Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()