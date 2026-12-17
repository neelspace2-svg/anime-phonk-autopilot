#!/usr/bin/env python3
"""
Render Roronoa Zoro paper-cutout HTML animation to MP4 using FFmpeg.
Uses Chromium/Chrome to render HTML to frames, then FFmpeg to create video.
"""

import subprocess
import os
import tempfile
import time

# Configuration
OUTPUT_FILE = "zoro_paper_cutout.mp4"
HTML_FILE = "zoro_paper_cutout.html"
DURATION = 30  # seconds
FPS = 30  # frames per second
TOTAL_FRAMES = DURATION * FPS  # 900 frames
FRAME_WIDTH = 1080
FRAME_HEIGHT = 1920

def check_chromium():
    """Check if Chromium or Chrome is available."""
    for browser in ["chromium", "chrome", "google-chrome"]:
        try:
            result = subprocess.run([browser, "--version"], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print(f"Found: {browser} {result.stdout.strip()}")
                return browser
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return None

def render_frame(browser, frame_idx, output_path):
    """Render a single frame using Chromium/Chrome."""
    # Calculate animation progress (0 to 1 over 30 seconds)
    progress = frame_idx / (TOTAL_FRAMES - 1)
    
    # JavaScript to set animation state
    js_code = f"""
    // Trigger any CSS animations to current frame
    const style = document.documentElement.style;
    // Rotate paper based on time (subtle tilt effect)
    const rotate = {progress * 20}deg;  // Max 20deg tilt
    document.querySelector('.paper').style.transform = 'rotate({rotate}deg) rotateX(5deg) rotateY(0deg)';
    
    // Rotate sword slightly
    document.querySelector('.sword').style.transform = 'rotate({-10 + progress * 5}deg)';
    
    // Move debris slightly
    const debris1 = document.querySelector('.debris-1');
    debris1.style.left = (100 + {progress * 50}%) + 'px';
    debris1.style.top = (100 + {progress * 30}%) + 'px';
    
    const debris2 = document.querySelector('.debris-2');
    debris2.style.left = (600 + {progress * 80}%) + 'px';
    debris2.style.top = (400 + {progress * 40}%) + 'px';
    
    const debris3 = document.querySelector('.debris-3');
    debris3.style.left = (calc(100% - 100 + {progress * 60}%)) + 'px';
    debris3.style.bottom = (200 + {progress * 50}%) + 'px';
    """
    
    # Generate HTML with inline script to capture frame
    frame_html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Frame {frame_idx}</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{ width: {FRAME_WIDTH}px; height: {FRAME_HEIGHT}px; background: #0a0a1a; overflow: hidden; position: relative; }}
            .paper-container {{ width: 800px; height: 800px; position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%) rotate(15deg); perspective: 1000px; }}
            .paper {{ width: 800px; height: 800px; background: #f5f0e2; border: 4px solid #d4c6b8; border-radius: 4px; box-shadow: 0 0 0 1px #c2b5a5, 0 10px 30px rgba(0,0,0,0.3), inset 0 1px 0 rgba(255,255,255,0.2); position: relative; transition: transform 0.1s; transform-style: preserve-3d; }}
            .paper::before {{ content: ''; position: absolute; top: 0; left: 0; right: 0; height: 1px; background: linear-gradient(90deg, transparent, rgba(0,0,0,0.3), transparent); }}
            .paper::after {{ content: ''; position: absolute; bottom: 0; left: 0; right: 0; height: 1px; background: linear-gradient(90deg, transparent, rgba(0,0,0,0.2), transparent); }}
            .zoro-text {{ font-family: 'Georgia', serif; font-size: 120px; font-weight: bold; color: #8b0000; text-align: center; padding: 100px 20px 20px; text-shadow: 2px 2px 0 #d4c6b8, -2px -2px 0 #d4c6b8, 2px -2px 0 #d4c6b8, -2px 2px 0 #d4c6b8; letter-spacing: 8px; text-transform: uppercase; }}
            .sword {{ position: absolute; bottom: 80px; left: 50%; transform: translateX(-50%) rotate(-10deg); width: 300px; height: 50px; background: linear-gradient(135deg, #cd853f, #8b5a2b); border: 3px solid #8b4513; border-radius: 2px 2px 0 0; box-shadow: 0 5px 15px rgba(0,0,0,0.3), inset 0 1px 0 rgba(255,255,255,0.1); }}
            .sword::before {{ content: ''; position: absolute; top: -10px; left: 50%; transform: translateX(-50%); width: 0; height: 0; border-left: 20px solid transparent; border-right: 20px solid transparent; border-bottom: 30px solid #8b4513; }}
            .swirl {{ position: absolute; border: 2px solid rgba(139, 0, 0, 0.4); border-radius: 50%; opacity: 0.5; }}
            .swirl-1 {{ width: 300px; height: 300px; top: -50px; left: -50px; }}
            .swirl-2 {{ width: 200px; height: 200px; bottom: -30px; right: -30px; }}
            .debris {{ position: absolute; background: #8b0000; border: 1px solid #a52a2a; opacity: 0.7; }}
            .debris-1 {{ width: 40px; height: 40px; top: 100px; left: 100px; }}
            .debris-2 {{ width: 30px; height: 30px; top: 400px; left: 600px; }}
            .debris-3 {{ width: 50px; height: 50px; bottom: 200px; right: 100px; }}
            .cut-line {{ position: absolute; border: 1px dashed #8b0000; opacity: 0.4; }}
            .cut-line-v {{ height: 100%; width: 2px; left: 50%; transform: translateX(-50%); }}
            .cut-line-h {{ width: 100%; height: 2px; top: 50%; transform: translateY(-50%); }}
            .title {{ position: absolute; top: 30px; left: 50%; transform: translateX(-50%); font-family: 'Georgia', serif; font-size: 40px; color: #ffd700; text-shadow: 2px 2px 4px rgba(0,0,0,0.5); }}
        </style>
    </head>
    <body>
        <div class="title">Roronoa Zoro Paper Cutout</div>
        
        <div class="paper-container">
            <div class="paper">
                <div class="zoro-text">RORONOA ZORO</div>
                <div class="sword"></div>
                <div class="swirl swirl-1"></div>
                <div class="swirl swirl-2"></div>
                <div class="debris debris-1"></div>
                <div class="debris debris-2"></div>
                <div class="debris debris-3"></div>
                <div class="cut-line cut-line-v"></div>
                <div class="cut-line cut-line-h"></div>
            </div>
        </div>
        
        <script>
            // Apply frame-specific transformations
            const progress = {progress};
            const style = document.documentElement.style;
            
            // Subtle tilt animation
            const rotate = {progress * 20}deg;
            document.querySelector('.paper').style.transform = 'rotate({rotate}deg) rotateX(5deg) rotateY(0deg)';
            
            // Rotate sword slightly based on progress
            document.querySelector('.sword').style.transform = 'rotate({-10 + progress * 5}deg)';
            
            // Move debris slightly
            const debris1 = document.querySelector('.debris-1');
            debris1.style.left = (100 + {progress * 50}%) + 'px';
            debris1.style.top = (100 + {progress * 30}%) + 'px';
            
            const debris2 = document.querySelector('.debris-2');
            debris2.style.left = (600 + {progress * 80}%) + 'px';
            debris2.style.top = (400 + {progress * 40}%) + 'px';
            
            const debris3 = document.querySelector('.debris-3');
            debris3.style.left = (calc(100% - 100 + {progress * 60}%)) + 'px';
            debris3.style.bottom = (200 + {progress * 50}%) + 'px';
        </script>
    </body>
    </html>
    """
    
    with open(output_path, "w") as f:
        f.write(frame_html)
    
    # Launch browser and capture screenshot
    try:
        # Use headless mode
        cmd = [browser, "--headless", "--disable-gpu", 
               "--no-sandbox", "--disable-dev-shm-usage",
               "--window-size={},{}".format(FRAME_WIDTH, FRAME_HEIGHT),
               output_path]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result.returncode == 0
    except Exception as e:
        print(f"Error rendering frame {frame_idx}: {e}")
        return False

def main():
    print("Checking for Chromium/Chrome...")
    browser = check_chromium()
    
    if not browser:
        print("ERROR: No Chromium/Chrome found. Please install it first.")
        return
    
    print(f"Using {browser} for rendering")
    print(f"Rendering {TOTAL_FRAMES} frames at {FPS} FPS for {DURATION} seconds...")
    
    # Create temporary directory for frames
    with tempfile.TemporaryDirectory(prefix="zoro_frames_") as frame_dir:
        # Render first frame to test
        print("\nRendering test frame...")
        first_frame = os.path.join(frame_dir, "frame_0000.png")
        success = render_frame(browser, 0, first_frame)
        
        if not success:
            print("ERROR: Failed to render first frame")
            return
        
        print("First frame rendered successfully")
        
        # Render all frames
        print(f"\nRendering all {TOTAL_FRAMES} frames...")
        start_time = time.time()
        
        for i in range(TOTAL_FRAMES):
            frame_path = os.path.join(frame_dir, f"frame_{i:04d}.png")
            success = render_frame(browser, i, frame_path)
            
            if i % 100 == 0:
                elapsed = time.time() - start_time
                print(f"  Frame {i}/{TOTAL_FRAMES} ({i/TOTAL_FRAMES*100:.1f}%) - {elapsed:.1f}s elapsed")
            
            if not success:
                print(f"WARNING: Frame {i} failed, continuing...")
        
        elapsed = time.time() - start_time
        print(f"\nAll frames rendered in {elapsed:.1f} seconds")
        
        # Create video using FFmpeg
        print("\nCreating video with FFmpeg...")
        
        # Check for FFmpeg
        ffmpeg_path = None
        try:
            result = subprocess.run(["ffmpeg", "-version"], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                ffmpeg_path = "ffmpeg"
                print("FFmpeg found")
        except:
            print("FFmpeg not found, attempting to install...")
            # Try to install FFmpeg
            subprocess.run(["apt-get", "update"], capture_output=True)
            subprocess.run(["apt-get", "install", "-y", "ffmpeg"], capture_output=True)
            ffmpeg_path = "ffmpeg"
        
        # Create video from image sequence
        cmd = [
            ffmpeg_path,
            "-y",
            "-framerate", str(FPS),
            "-i", os.path.join(frame_dir, "frame_%04d.png"),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-t", str(DURATION),
            OUTPUT_FILE
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"\n✅ Video created: {OUTPUT_FILE}")
            print(f"   Duration: {DURATION} seconds at {FPS} FPS")
            print(f"   Resolution: {FRAME_WIDTH}x{FRAME_HEIGHT}")
        else:
            print(f"\n❌ FFmpeg error: {result.stderr}")

if __name__ == "__main__":
    main()