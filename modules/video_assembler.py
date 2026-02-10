"""
Video Assembler Module
Assembles the final video with captions, overlays, and background music.
Uses MoviePy for video editing and Whisper for subtitle timing.
"""
import whisper
from moviepy.editor import (
    VideoFileClip, AudioFileClip, ImageClip, TextClip,
    CompositeVideoClip, CompositeAudioClip, ColorClip,
    concatenate_audioclips
)
from pathlib import Path
from datetime import datetime
import numpy as np
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import (
    CAPTION_STYLE, VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS,
    MUSIC_DIR, MUSIC_VOLUME, OUTPUT_DIR, FONTS_DIR
)


# Load Whisper model (lazy loading)
_whisper_model = None


def _get_whisper_model():
    """Lazy load Whisper model."""
    global _whisper_model
    if _whisper_model is None:
        print("Loading Whisper model...")
        _whisper_model = whisper.load_model("base")
        print("Whisper model loaded!")
    return _whisper_model


def transcribe_with_timestamps(audio_path: str) -> list:
    """
    Transcribe audio and get word-level timestamps.
    
    Args:
        audio_path: Path to audio file
    
    Returns:
        list: List of dicts with 'word', 'start', 'end' keys
    """
    model = _get_whisper_model()
    
    print("Transcribing audio with Whisper...")
    result = model.transcribe(
        audio_path,
        word_timestamps=True,
        language="en"
    )
    
    # Extract word-level timestamps
    words = []
    for segment in result.get("segments", []):
        for word_info in segment.get("words", []):
            words.append({
                "word": word_info["word"].strip(),
                "start": word_info["start"],
                "end": word_info["end"]
            })
    
    print(f"Transcribed {len(words)} words")
    return words


def create_word_caption_clips(
    words: list,
    style: dict = None
) -> list:
    """
    Create animated word-by-word caption clips.
    
    Args:
        words: List of word dicts with timestamps
        style: Caption style config
    
    Returns:
        list: List of TextClip objects
    """
    style = style or CAPTION_STYLE
    clips = []
    
    # Check if custom font exists, otherwise use default
    font = style.get("font", "Arial-Bold")
    if not Path(font).exists():
        font = "Arial-Bold"
    
    # Group words into phrases (3 words at a time for readability)
    words_per_group = style.get("words_per_caption", 3)
    
    for i in range(0, len(words), words_per_group):
        group = words[i:i + words_per_group]
        
        if not group:
            continue
        
        # Combine words into phrase
        phrase = " ".join([w["word"] for w in group])
        start_time = group[0]["start"]
        end_time = group[-1]["end"]
        duration = end_time - start_time
        
        # Create text clip
        txt_clip = TextClip(
            phrase.upper(),  # Uppercase for impact
            fontsize=style.get("font_size", 70),
            color=style.get("color", "white"),
            font=font,
            stroke_color=style.get("stroke_color", "black"),
            stroke_width=style.get("stroke_width", 3),
            method="caption",
            size=(VIDEO_WIDTH - 100, None),  # Leave margins
            align="center"
        )
        
        # Position at center of screen
        txt_clip = txt_clip.set_position(("center", "center"))
        txt_clip = txt_clip.set_start(start_time)
        txt_clip = txt_clip.set_duration(duration)
        
        clips.append(txt_clip)
    
    return clips


def create_highlighted_captions(
    words: list,
    style: dict = None
) -> list:
    """
    Create captions with current word highlighted (Evolving AI style).
    
    Args:
        words: List of word dicts with timestamps
        style: Caption style config
    
    Returns:
        list: List of composite TextClip objects
    """
    style = style or CAPTION_STYLE
    clips = []
    
    font = style.get("font", "Arial-Bold")
    if not Path(font).exists():
        font = "Arial-Bold"
    
    highlight_color = style.get("highlight_color", "#FFE135")
    normal_color = style.get("color", "white")
    
    # Group into phrases
    words_per_group = style.get("words_per_caption", 3)
    
    for group_idx in range(0, len(words), words_per_group):
        group = words[group_idx:group_idx + words_per_group]
        
        if not group:
            continue
        
        group_start = group[0]["start"]
        group_end = group[-1]["end"]
        
        # For each word in the group, create a version where that word is highlighted
        for word_idx, current_word in enumerate(group):
            # Build the phrase with highlighting
            parts = []
            for j, w in enumerate(group):
                if j == word_idx:
                    parts.append(w["word"].upper())
                else:
                    parts.append(w["word"].upper())
            
            phrase = " ".join(parts)
            
            # Create the text clip
            txt_clip = TextClip(
                phrase,
                fontsize=style.get("font_size", 70),
                color=highlight_color if word_idx == 0 else normal_color,
                font=font,
                stroke_color=style.get("stroke_color", "black"),
                stroke_width=style.get("stroke_width", 3),
                method="caption",
                size=(VIDEO_WIDTH - 100, None),
                align="center"
            )
            
            txt_clip = txt_clip.set_position(("center", "center"))
            txt_clip = txt_clip.set_start(current_word["start"])
            txt_clip = txt_clip.set_duration(current_word["end"] - current_word["start"])
            
            clips.append(txt_clip)
    
    return clips


def add_background_music(
    video_clip,
    music_path: str = None,
    volume: float = None
):
    """
    Add background music to video at low volume.
    
    Args:
        video_clip: MoviePy video clip
        music_path: Path to music file (optional, uses first from music dir)
        volume: Volume level (0.0 to 1.0)
    
    Returns:
        VideoClip with background music added
    """
    volume = volume or MUSIC_VOLUME
    
    # Find music file
    if music_path is None:
        music_files = list(MUSIC_DIR.glob("*.mp3")) + list(MUSIC_DIR.glob("*.wav"))
        if not music_files:
            print("No background music found in assets/music/")
            return video_clip
        music_path = str(music_files[0])
    
    if not Path(music_path).exists():
        print(f"Music file not found: {music_path}")
        return video_clip
    
    print(f"Adding background music: {music_path}")
    
    # Load music
    music = AudioFileClip(music_path)
    
    # Loop music to match video duration
    if music.duration < video_clip.duration:
        loops_needed = int(video_clip.duration / music.duration) + 1
        music = concatenate_audioclips([music] * loops_needed)
    
    # Trim to video length
    music = music.subclip(0, video_clip.duration)
    
    # Set volume
    music = music.volumex(volume)
    
    # Combine with original audio
    if video_clip.audio:
        final_audio = CompositeAudioClip([video_clip.audio, music])
    else:
        final_audio = music
    
    return video_clip.set_audio(final_audio)


def create_background(duration: float, color: tuple = (15, 15, 25)) -> ColorClip:
    """Create a solid color background clip."""
    return ColorClip(
        size=(VIDEO_WIDTH, VIDEO_HEIGHT),
        color=color,
        duration=duration
    )


def assemble_video(
    avatar_video: str,
    audio_path: str,
    output_path: str = None,
    add_captions: bool = True,
    caption_style: str = "word_pop",  # "word_pop" or "highlighted"
    add_music: bool = True
) -> str:
    """
    Assemble the final video with all components.
    
    Args:
        avatar_video: Path to animated avatar video
        audio_path: Path to voice audio
        output_path: Output video path
        add_captions: Whether to add captions
        caption_style: "word_pop" or "highlighted"
        add_music: Whether to add background music
    
    Returns:
        str: Path to final video
    """
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"final_{timestamp}.mp4")
    
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    print("Assembling final video...")
    
    # Load avatar video
    avatar_clip = VideoFileClip(avatar_video)
    
    # Resize to fit vertical format
    avatar_clip = avatar_clip.resize(height=int(VIDEO_HEIGHT * 0.6))
    avatar_clip = avatar_clip.set_position(("center", "center"))
    
    # Create background
    background = create_background(avatar_clip.duration)
    
    # Build layer list
    layers = [background, avatar_clip]
    
    # Add captions if requested
    if add_captions:
        print("Generating captions...")
        words = transcribe_with_timestamps(audio_path)
        
        if caption_style == "highlighted":
            caption_clips = create_highlighted_captions(words)
        else:
            caption_clips = create_word_caption_clips(words)
        
        layers.extend(caption_clips)
    
    # Composite all layers
    final_video = CompositeVideoClip(layers, size=(VIDEO_WIDTH, VIDEO_HEIGHT))
    
    # Add background music
    if add_music:
        final_video = add_background_music(final_video)
    
    # Export
    print(f"Exporting video to: {output_path}")
    final_video.write_videofile(
        output_path,
        fps=VIDEO_FPS,
        codec="libx264",
        audio_codec="aac",
        threads=4,
        preset="medium"
    )
    
    # Cleanup
    avatar_clip.close()
    final_video.close()
    
    print(f"Final video saved: {output_path}")
    return output_path


if __name__ == "__main__":
    print("Video Assembler Module")
    print("=" * 50)
    print(f"Video dimensions: {VIDEO_WIDTH}x{VIDEO_HEIGHT}")
    print(f"FPS: {VIDEO_FPS}")
    print(f"Caption style: {CAPTION_STYLE}")
    print("\nTo test transcription:")
    print("  from modules.video_assembler import transcribe_with_timestamps")
    print("  words = transcribe_with_timestamps('path/to/audio.wav')")
