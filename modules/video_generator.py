"""
Video Generator Module
Converts a static image into a 10-second vertical video (Reel) with background music.
"""
import os
import random
from pathlib import Path

def create_reel_from_image(image_path: str, output_video_path: str, music_folder: str = "music", duration: int = 10) -> bool:
    """
    Creates an MP4 video from an image and a random MP3 file.
    """
    try:
        from moviepy.editor import ImageClip, AudioFileClip
    except ImportError:
        print("  ⚠️ MoviePy is not installed. Please run: pip install moviepy")
        return False
        
    image_file = Path(image_path)
    if not image_file.exists():
        print(f"  ✗ Image not found: {image_path}")
        return False
        
    music_dir = Path(__file__).parent.parent / music_folder
    if not music_dir.exists() or not any(music_dir.iterdir()):
        print("  ⚠️ No music found! Please create a 'music' folder and add some .mp3 files.")
        return False
        
    # Get random MP3
    mp3_files = list(music_dir.glob("*.mp3"))
    if not mp3_files:
        print("  ⚠️ No .mp3 files found in the music folder!")
        return False
        
    chosen_audio_path = random.choice(mp3_files)
    print(f"  🎵 Selected background music: {chosen_audio_path.name}")
    
    try:
        from moviepy.editor import ImageClip, AudioFileClip, ColorClip, CompositeVideoClip
        # Load image
        image_clip = ImageClip(str(image_file))
        
        # Resize image to fit screen width (1080) while maintaining aspect ratio
        image_clip = image_clip.resize(width=1080).set_duration(duration)
        
        # Create a 9:16 black background (1080x1920) for Instagram Reels
        bg_clip = ColorClip(size=(1080, 1920), color=(0,0,0)).set_duration(duration)
        
        # Center the image on the background
        video = CompositeVideoClip([bg_clip, image_clip.set_position("center")]).set_duration(duration)
        
        # Load audio, loop it or trim it to match video duration
        audio_clip = AudioFileClip(str(chosen_audio_path))
        if audio_clip.duration < duration:
            # If audio is shorter than 10s, loop it (or just use what's there)
            pass 
        
        # Trim audio to exactly 'duration' seconds so it ends with the video
        audio_clip = audio_clip.subclip(0, min(audio_clip.duration, duration))
        
        # Set audio to image clip
        video = image_clip.set_audio(audio_clip)
        
        # Write to file (fps=24 is enough for a static image)
        print("  🎬 Generating MP4 Reel with music...")
        video.write_videofile(
            output_video_path,
            fps=24,
            codec="libx264",
            audio_codec="aac",
            logger=None  # Disable verbose moviepy logs
        )
        
        # Cleanup moviepy objects
        video.close()
        audio_clip.close()
        image_clip.close()
        
        print(f"  ✓ Reel saved to: {output_video_path}")
        return True
        
    except Exception as e:
        print(f"  ✗ Error generating video: {e}")
        return False
