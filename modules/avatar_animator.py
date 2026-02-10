"""
Avatar Animator Module
Animates a static image to create a talking head video using LivePortrait.
"""
import subprocess
import shutil
from pathlib import Path
from datetime import datetime
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import AVATARS_DIR, OUTPUT_DIR, BASE_DIR


# LivePortrait installation path
LIVEPORTRAIT_DIR = BASE_DIR / "LivePortrait"


def check_liveportrait_installed() -> bool:
    """Check if LivePortrait is installed."""
    return LIVEPORTRAIT_DIR.exists() and (LIVEPORTRAIT_DIR / "inference.py").exists()


def install_liveportrait():
    """Clone and setup LivePortrait if not installed."""
    if check_liveportrait_installed():
        print("LivePortrait already installed.")
        return True
    
    print("Installing LivePortrait...")
    print("This may take a few minutes...")
    
    try:
        # Clone the repository
        subprocess.run(
            ["git", "clone", "https://github.com/KwaiVGI/LivePortrait.git"],
            cwd=str(BASE_DIR),
            check=True
        )
        
        # Install requirements
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            cwd=str(LIVEPORTRAIT_DIR),
            check=True
        )
        
        print("LivePortrait installed successfully!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Error installing LivePortrait: {e}")
        return False


def get_default_avatar() -> str:
    """Get path to default avatar image."""
    # Check for existing avatars
    avatar_files = list(AVATARS_DIR.glob("*.png")) + list(AVATARS_DIR.glob("*.jpg"))
    
    if avatar_files:
        return str(avatar_files[0])
    
    # No avatar found - user needs to add one
    return None


def animate_avatar(
    image_path: str,
    audio_path: str,
    output_path: str = None
) -> str:
    """
    Animate a static image to create a talking head video.
    
    Uses LivePortrait for lip-sync animation.
    
    Args:
        image_path: Path to the avatar image
        audio_path: Path to the audio file
        output_path: Optional output video path
    
    Returns:
        str: Path to the generated video
    """
    if not check_liveportrait_installed():
        raise RuntimeError(
            "LivePortrait not installed. Run:\n"
            "python -c \"from modules.avatar_animator import install_liveportrait; install_liveportrait()\""
        )
    
    # Validate inputs
    if not Path(image_path).exists():
        raise FileNotFoundError(f"Avatar image not found: {image_path}")
    
    if not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    # Generate output path if not provided
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"avatar_{timestamp}.mp4")
    
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    print(f"Animating avatar...")
    print(f"  Image: {image_path}")
    print(f"  Audio: {audio_path}")
    
    # Run LivePortrait inference
    # LivePortrait uses a driving video or audio to animate the source image
    try:
        result = subprocess.run(
            [
                sys.executable,
                "inference.py",
                "--source_image", str(image_path),
                "--driving_audio", str(audio_path),
                "--output_path", str(output_path),
            ],
            cwd=str(LIVEPORTRAIT_DIR),
            capture_output=True,
            text=True,
            check=True
        )
        
        print(f"Avatar video saved to: {output_path}")
        return output_path
        
    except subprocess.CalledProcessError as e:
        print(f"LivePortrait error: {e.stderr}")
        raise RuntimeError(f"Failed to animate avatar: {e.stderr}")


def animate_with_sadtalker(
    image_path: str,
    audio_path: str,
    output_path: str = None
) -> str:
    """
    Alternative: Animate using SadTalker (simpler setup).
    
    SadTalker is often easier to set up than LivePortrait
    and produces good results for talking head videos.
    
    Args:
        image_path: Path to the avatar image
        audio_path: Path to the audio file
        output_path: Optional output video path
    
    Returns:
        str: Path to the generated video
    """
    # This is a fallback if LivePortrait doesn't work
    # SadTalker can be run via Gradio or locally
    
    raise NotImplementedError(
        "SadTalker integration not yet implemented. "
        "You can use the Hugging Face Space: https://huggingface.co/spaces/vinthony/SadTalker"
    )


def create_simple_avatar_video(
    image_path: str,
    audio_path: str,
    output_path: str = None
) -> str:
    """
    Create a simple video with static image and audio.
    
    This is a fallback when advanced animation isn't available.
    The result is just the image displayed while audio plays.
    
    Args:
        image_path: Path to the avatar image
        audio_path: Path to the audio file
        output_path: Optional output video path
    
    Returns:
        str: Path to the generated video
    """
    from moviepy import ImageClip, AudioFileClip
    
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"avatar_simple_{timestamp}.mp4")
    
    print("Creating simple avatar video (static image with audio)...")
    
    # Load audio to get duration
    audio = AudioFileClip(audio_path)
    
    # Create video from static image
    video = ImageClip(image_path).set_duration(audio.duration)
    video = video.set_audio(audio)
    
    # Resize to vertical format (9:16)
    video = video.resize(height=1920)
    if video.w > 1080:
        video = video.crop(x_center=video.w/2, width=1080)
    
    # Export
    video.write_videofile(
        output_path,
        fps=30,
        codec="libx264",
        audio_codec="aac"
    )
    
    # Clean up
    audio.close()
    video.close()
    
    print(f"Video saved to: {output_path}")
    return output_path


if __name__ == "__main__":
    # Test module info
    print("Avatar Animator Module")
    print("=" * 50)
    print(f"LivePortrait installed: {check_liveportrait_installed()}")
    print(f"Default avatar: {get_default_avatar()}")
    print("\nTo install LivePortrait, run:")
    print("  python -c \"from modules.avatar_animator import install_liveportrait; install_liveportrait()\"")
