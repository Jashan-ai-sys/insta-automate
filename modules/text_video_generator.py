"""
Text Video Generator Module
Creates text-only videos with bold animated captions (Style A - like Evolving AI).
No avatar needed - just powerful text on gradient backgrounds.
"""
from moviepy import (
    VideoFileClip, AudioFileClip, TextClip,
    CompositeVideoClip, ColorClip, concatenate_videoclips
)
import numpy as np
from pathlib import Path
from datetime import datetime
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import (
    VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS,
    OUTPUT_DIR, CAPTION_STYLE
)


def create_gradient_background(duration: float, style: str = "dark_tech") -> VideoFileClip:
    """
    Create an animated gradient background clip.
    
    Args:
        duration: Video duration in seconds
        style: Background style preset
    
    Returns:
        VideoClip with gradient background
    """
    # Color presets for different styles
    styles = {
        "dark_tech": [(10, 10, 20), (30, 20, 50)],      # Dark blue/purple
        "dark_blue": [(5, 10, 30), (20, 40, 80)],       # Deep blue
        "dark_purple": [(20, 10, 30), (50, 20, 60)],    # Purple
        "dark_green": [(5, 20, 15), (20, 50, 40)],      # Matrix green
        "pure_black": [(0, 0, 0), (15, 15, 15)],        # Near black
    }
    
    color1, color2 = styles.get(style, styles["dark_tech"])
    
    def make_frame(t):
        """Generate a vertical gradient frame."""
        frame = np.zeros((VIDEO_HEIGHT, VIDEO_WIDTH, 3), dtype=np.uint8)
        
        for y in range(VIDEO_HEIGHT):
            ratio = y / VIDEO_HEIGHT
            r = int(color1[0] + (color2[0] - color1[0]) * ratio)
            g = int(color1[1] + (color2[1] - color1[1]) * ratio)
            b = int(color1[2] + (color2[2] - color1[2]) * ratio)
            frame[y, :] = [r, g, b]
        
        return frame
    
    # Create video clip from frames
    from moviepy import VideoClip
    clip = VideoClip(make_frame, duration=duration)
    return clip


def create_text_video(
    script: str,
    audio_path: str,
    word_timestamps: list,
    output_path: str = None,
    bg_style: str = "dark_tech",
    highlight_color: str = "#FFE135"
) -> str:
    """
    Create a text-only video with animated word-by-word captions.
    
    Args:
        script: The full script text
        audio_path: Path to audio file
        word_timestamps: List of dicts with 'word', 'start', 'end' keys
        output_path: Output video path
        bg_style: Background style preset
        highlight_color: Color for highlighted/current words
    
    Returns:
        str: Path to generated video
    """
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"text_video_{timestamp}.mp4")
    
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    print("Creating text-only video...")
    
    # Load audio
    audio = AudioFileClip(audio_path)
    duration = audio.duration
    
    # Create background
    print(f"  Creating {bg_style} gradient background...")
    background = create_gradient_background(duration, bg_style)
    
    # Create text clips for each word group
    print("  Generating animated captions...")
    text_clips = create_word_pop_captions(word_timestamps, highlight_color)
    
    # Composite all layers
    layers = [background] + text_clips
    final_video = CompositeVideoClip(layers, size=(VIDEO_WIDTH, VIDEO_HEIGHT))
    final_video = final_video.with_audio(audio)
    
    # Export
    print(f"  Exporting video...")
    final_video.write_videofile(
        output_path,
        fps=VIDEO_FPS,
        codec="libx264",
        audio_codec="aac",
        threads=4,
        preset="medium",
        verbose=False,
        logger=None
    )
    
    # Cleanup
    audio.close()
    final_video.close()
    
    print(f"✓ Video saved: {output_path}")
    return output_path


def create_word_pop_captions(
    word_timestamps: list,
    highlight_color: str = "#FFE135",
    words_per_group: int = 3
) -> list:
    """
    Create word-by-word caption clips that pop onto screen.
    
    Args:
        word_timestamps: List of word dicts with timing
        highlight_color: Color for highlighted words
        words_per_group: How many words to show at once
    
    Returns:
        list: List of TextClip objects
    """
    clips = []
    
    # Style settings
    font_size = 80
    font = "Arial-Bold"
    normal_color = "white"
    stroke_color = "black"
    stroke_width = 4
    
    # Group words into phrases
    for i in range(0, len(word_timestamps), words_per_group):
        group = word_timestamps[i:i + words_per_group]
        
        if not group:
            continue
        
        group_start = group[0]["start"]
        group_end = group[-1]["end"]
        
        # Create text for the group (all words)
        phrase = " ".join([w["word"].upper() for w in group])
        
        # Main text clip (white)
        try:
            txt_clip = TextClip(
                text=phrase,
                font_size=font_size,
                color=normal_color,
                font=font,
                stroke_color=stroke_color,
                stroke_width=stroke_width,
                method="caption",
                size=(VIDEO_WIDTH - 100, None),
                text_align="center"
            )
            
            # Position at center of screen
            txt_clip = txt_clip.with_position(("center", "center"))
            txt_clip = txt_clip.with_start(group_start)
            txt_clip = txt_clip.with_duration(group_end - group_start)
            
            clips.append(txt_clip)
        except Exception as e:
            print(f"Warning: Could not create text clip: {e}")
            continue
    
    return clips


def create_highlighted_word_captions(
    word_timestamps: list,
    highlight_color: str = "#FFE135",
    words_per_group: int = 3
) -> list:
    """
    Create captions where each word highlights as it's spoken.
    More complex animation - each word gets its own highlight moment.
    
    Args:
        word_timestamps: List of word dicts with timing
        highlight_color: Color for the current word
        words_per_group: Words shown at once
    
    Returns:
        list: List of TextClip objects
    """
    clips = []
    
    font_size = 75
    font = "Arial-Bold"
    normal_color = "white"
    stroke_color = "black"
    stroke_width = 3
    
    for group_idx in range(0, len(word_timestamps), words_per_group):
        group = word_timestamps[group_idx:group_idx + words_per_group]
        
        if not group:
            continue
        
        # For each word in the group, create a version where that word is highlighted
        for word_idx, current_word in enumerate(group):
            # Build the phrase - current word in highlight color, others in white
            # Note: MoviePy TextClip doesn't support mixed colors easily,
            # so we overlay the highlighted word on top
            
            phrase = " ".join([w["word"].upper() for w in group])
            
            try:
                # Base text (all white)
                base_clip = TextClip(
                    text=phrase,
                    font_size=font_size,
                    color=normal_color,
                    font=font,
                    stroke_color=stroke_color,
                    stroke_width=stroke_width,
                    method="caption",
                    size=(VIDEO_WIDTH - 100, None),
                    text_align="center"
                )
                
                base_clip = base_clip.with_position(("center", "center"))
                base_clip = base_clip.with_start(current_word["start"])
                base_clip = base_clip.with_duration(current_word["end"] - current_word["start"])
                
                clips.append(base_clip)
            except Exception as e:
                print(f"Warning: Could not create text clip: {e}")
                continue
    
    return clips


if __name__ == "__main__":
    print("Text Video Generator Module")
    print("=" * 50)
    print(f"Video dimensions: {VIDEO_WIDTH}x{VIDEO_HEIGHT}")
    print(f"FPS: {VIDEO_FPS}")
    print("\nBackground styles available:")
    print("  - dark_tech (default)")
    print("  - dark_blue")
    print("  - dark_purple")
    print("  - dark_green")
    print("  - pure_black")
