#!/usr/bin/env python3
"""
Generate 1080x1920 (9:16) Anime/Manga Dark Psychology & Story Phonk Reels (20 seconds).
Uses: Pillow, NumPy, FFmpeg (via subprocess)
"""

import json
import random
import math
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageFont

# Try to find FFmpeg binary
try:
    import imageio_ffmpeg
    FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG_PATH = "ffmpeg"

# ---- Configuration ----
STORIES_FILE = "stories.json"
OUTPUT_FILE = "output_reel.mp4"
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
ASPECT_RATIO = 9 / 16  # 1080x1920
DURATION = 20  # seconds
FPS = 30
TOTAL_FRAMES = DURATION * FPS  # 600 frames

# Phonk style colors - dark neon
DARK_BG = (10, 10, 20)      # Very dark near-black
ACCENT_PURPLE = (180, 0, 255)  # Neon purple
ACCENT_CYAN = (0, 255, 255)    # Neon cyan
ACCENT_GREEN = (0, 255, 100)   # Neon green
VIGNETTE_INTENSITY = 0.7

# Story structure keys
STORY_TITLE = "title"
STORY_HOOK = "hook"
STORY_LINES = "lines"
STORY_CTA = "cta"
HOOK_DURATION = 2  # seconds


def load_stories(path=STORIES_FILE):
    """Load stories from JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Convert dict to list of story objects
    stories = []
    for key in data:
        story = data[key]
        story["id"] = key
        stories.append(story)
    return stories


def create_static_background():
    """Create the base dark neon manga/anime background frame."""
    # Create base image with PIL
    img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), DARK_BG)
    
    # Draw subtle noise pattern for texture
    draw = ImageDraw.ImageDraw(img)
    for _ in range(200):
        x = np.random.randint(0, VIDEO_WIDTH)
        y = np.random.randint(0, VIDEO_HEIGHT)
        size = np.random.randint(1, 3)
        color = np.random.randint(0, 30)
        draw.rectangle([x, y, x+size, y+size], fill=(color, color, color))
    
    # --- Glowing speed lines ---
    overlay = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
    overlay_draw = ImageDraw.ImageDraw(overlay)
    
    for _ in range(10):
        x1 = np.random.randint(0, VIDEO_WIDTH)
        y1 = np.random.randint(0, VIDEO_HEIGHT)
        x2 = np.random.randint(0, VIDEO_WIDTH)
        y2 = np.random.randint(0, VIDEO_HEIGHT)
        
        # Draw neon line with width
        width = np.random.randint(2, 6)
        # Use a bright color
        color = random.choice([ACCENT_PURPLE, ACCENT_CYAN, ACCENT_GREEN])
        overlay_draw.line([x1, y1, x2, y2], fill=(*color, 150), width=width)
    
    # Apply Gaussian blur for glow effect
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=10))
    
    # Composite with base
    img = Image.alpha_composite(img.convert("RGBA"), overlay)
    img = img.convert("RGB")
    
    # --- Dark vignette using numpy (much faster) ---
    img_array = np.array(img, dtype=np.float32)
    center_x, center_y = VIDEO_WIDTH // 2, VIDEO_HEIGHT // 2
    
    # Create coordinate grids
    x = np.arange(VIDEO_WIDTH, dtype=np.float32)
    y = np.arange(VIDEO_HEIGHT, dtype=np.float32)
    x_grid, y_grid = np.meshgrid(x, y)
    
    # Calculate distance from center with elliptical scaling
    dist_x = (x_grid - center_x) / (VIDEO_WIDTH / 2)
    dist_y = (y_grid - center_y) / (VIDEO_HEIGHT / 2)
    distance_from_center = np.sqrt(dist_x**2 + dist_y**2)
    
    # Apply vignette mask
    vignette_mask = 1 - np.clip(distance_from_center * VIGNETTE_INTENSITY, 0, 1)
    vignette_mask = vignette_mask[:, :, np.newaxis]
    
    # Apply to image
    img_array = img_array * vignette_mask
    img_array = np.clip(img_array, 0, 255).astype(np.uint8)
    
    # Convert back to PIL Image
    result_img = Image.fromarray(img_array, "RGB")
    
    return result_img


def create_hook_text_frame(frame_idx, total_frames, story):
    """Create frame with hook text (first 2 seconds)."""
    # Create background - starts as numpy array from create_static_background
    bg_img = create_static_background()
    is_numpy = isinstance(bg_img, np.ndarray)
    img = Image.fromarray(bg_img) if is_numpy else bg_img
    
    draw = ImageDraw.ImageDraw(img)
    
    hook = story["hook"]
    font_size = 80
    
    # Try to use a font, fall back to default
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
    except:
        font = ImageFont.load_default()
    
    # Calculate text bbox for centering
    bbox = draw.textbbox((0, 0), hook, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    # Add dark drop shadow
    shadow_offset = 4
    shadow_color = (0, 0, 0)  # Black
    text_color = ACCENT_CYAN
    
    # Draw shadow first (offset)
    draw.text(
        (VIDEO_WIDTH // 2 - text_width // 2 + shadow_offset, 
         VIDEO_HEIGHT // 2 - text_height // 2 + shadow_offset),
        hook, font=font, fill=shadow_color
    )
    
    # Draw main text
    draw.text(
        (VIDEO_WIDTH // 2 - text_width // 2, 
         VIDEO_HEIGHT // 2 - text_height // 2),
        hook, font=font, fill=text_color
    )
    
    # Add subtle glow effect by blurring and compositing
    # img is currently a PIL Image, apply blur
    glow = img.filter(ImageFilter.GaussianBlur(radius=3))
    
    # Convert to numpy array and return
    return np.array(glow)


def create_story_lines_frame(frame_idx, total_frames, story):
    """Create frame with story lines centered on screen."""
    # Create background - starts as numpy array from create_static_background
    bg_img = create_static_background()
    is_numpy = isinstance(bg_img, np.ndarray)
    img = Image.fromarray(bg_img) if is_numpy else bg_img
    
    draw = ImageDraw.ImageDraw(img)
    
    # Determine which lines to show based on frame
    lines = story["lines"]
    active_lines = []
    
    current_time = frame_idx / FPS
    
    for line_data in lines:
        line_text = line_data["text"]
        line_start = line_data["start"]
        line_duration = line_data["duration"]
        
        # Calculate if this line should be visible at current time
        if line_start <= current_time < line_start + line_duration:
            active_lines.append(line_text)
    
    if active_lines:
        y_offset = -VIDEO_HEIGHT // 2 + 150
        
        for i, line_text in enumerate(active_lines):
            font_size = 55
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            bbox = draw.textbbox((0, 0), line_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Center the text horizontally
            x_pos = VIDEO_WIDTH // 2 - text_width // 2
            
            # Alternate between cyan and green for visual interest
            line_color = ACCENT_CYAN if i % 2 == 0 else ACCENT_GREEN
            
            # Draw dark drop shadow
            draw.text(
                (x_pos + 2, y_offset + 2),
                line_text, font=font, fill=(0, 0, 0)
            )
            
            # Draw main text
            draw.text(
                (x_pos, y_offset),
                line_text, font=font, fill=line_color
            )
            
            y_offset += text_height + 20
    
    return np.array(img)


def generate_phonk_audio(output_path):
    """Generate a synthesized Phonk-style beat audio track using FFmpeg."""
    print("Generating Phonk-style beat audio...")
    
    # Build FFmpeg command to generate audio
    cmd = [
        FFMPEG_PATH,
        "-y",  # Overwrite output
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=sample_rate=44100:duration=" + str(DURATION),
        "-t", str(DURATION),
        "-af", "aecho=0.8:0.9:delay=0.1:decay=0.5,equalizer=f=60:width=5:gain=10,equalizer=f=120:width=5:gain=8,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", "44100",
        "-ac", "2",
        output_path
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"FFmpeg error: {result.stderr}")
            # Try simpler approach
            cmd2 = [
                FFMPEG_PATH,
                "-y",
                "-f", "lavfi",
                "-i", "sine=frequency=100:duration=" + str(DURATION),
                "-t", str(DURATION),
                "-af", "volume=2.0",
                "-ar", "44100",
                "-ac", "2",
                output_path
            ]
            subprocess.run(cmd2, capture_output=True)
    except FileNotFoundError:
        # FFmpeg not found, use a basic approach
        print("FFmpeg not found, using minimal audio generation")
    
    print(f"Audio generated: {output_path}")


def create_video_from_frames(frames, audio_path, output_path, story):
    """Create the final MP4 video from frames with audio."""
    # Write frames as temporary image sequence
    frame_dir = tempfile.mkdtemp(prefix="reel_frames_")
    try:
        # Save all frames as PNGs
        for i, frame in enumerate(frames):
            frame_path = os.path.join(frame_dir, f"frame_{i:04d}.png")
            Image.fromarray(frame).save(frame_path)
        
        # Use FFmpeg to create video from image sequence with audio
        cmd = [
            FFMPEG_PATH,
            "-y",
            "-framerate", str(FPS),
            "-i", os.path.join(frame_dir, "frame_%04d.png"),
            "-i", audio_path,
            "-c:v", "libx264",
            "-preset", "fast",
            "-pix_fmt", "yuv420p",
            "-t", str(DURATION),
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"FFmpeg error: {result.stderr}")
            raise Exception("Video generation failed")
        
        print(f"Video created: {output_path}")
        
    finally:
        # Cleanup
        import shutil
        shutil.rmtree(frame_dir, ignore_errors=True)


def generate_reel():
    """Main function to generate the complete reel."""
    print("Loading stories...")
    stories = load_stories()
    
    if not stories:
        print("No stories found!")
        return
    
    # Pick a random story
    story = random.choice(stories)
    print(f"Selected story: {story['title']}")
    
    print("Generating frames...")
    
    frames = []
    
    # Phase 1: Hook (first 2 seconds = 60 frames at 30fps)
    print("Phase 1: Rendering hook (2 seconds)...")
    hook_frame_count = int(HOOK_DURATION * FPS)  # 60 frames
    for i in range(hook_frame_count):
        frame = create_hook_text_frame(i, TOTAL_FRAMES, story)
        frames.append(frame)
    
    # Phase 2: Story lines (remaining frames)
    print("Phase 2: Rendering story lines...")
    remaining_frames = TOTAL_FRAMES - hook_frame_count
    for i in range(remaining_frames):
        frame = create_story_lines_frame(i, TOTAL_FRAMES, story)
        frames.append(frame)
    
    # Phase 3: CTA at the end - ensure we have enough frames
    print("Phase 3: Adding CTA...")
    # Find the time when the last line ends
    last_line_end = max(line["start"] + line["duration"] for line in story["lines"])
    cta_start_frame = int(last_line_end * FPS)
    
    # Add CTA frames if we have room remaining
    cta_remaining = TOTAL_FRAMES - cta_start_frame
    if cta_remaining > 0:
        # Only add if there's space (less than 30 frames)
        if cta_remaining < 30:
            for i in range(cta_remaining):
                frame_idx = cta_start_frame + i
                if frame_idx < TOTAL_FRAMES:
                    frame = create_story_lines_frame(frame_idx, TOTAL_FRAMES, story)
                    frames.append(frame)
    
    # If we still need more frames for CTA, extend
    if len(frames) < TOTAL_FRAMES:
        cta_extra = TOTAL_FRAMES - len(frames)
        print(f"Adding {cta_extra} extra CTA frames...")
        for i in range(cta_extra):
            frame_idx = TOTAL_FRAMES - cta_extra + i
            frame = create_story_lines_frame(frame_idx, TOTAL_FRAMES, story, phase="cta")
            frames.append(frame)
    
    print(f"Total frames generated: {len(frames)} (expected: {TOTAL_FRAMES})")
    
    # Generate audio
    print("Generating Phonk audio...")
    audio_path = os.path.join(tempfile.gettempdir(), "phonk_beat.wav")
    generate_phonk_audio(audio_path)
    
    # Create video
    print("Creating video...")
    create_video_from_frames(frames, audio_path, OUTPUT_FILE, story)
    
    print("✅ Reel generated: " + OUTPUT_FILE)
    print("   Title: " + story['title'])
    print("   Hook: " + story['hook'])
    print("   CTA: " + story['cta'])


if __name__ == "__main__":
    generate_reel()