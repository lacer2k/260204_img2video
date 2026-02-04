"""Video generator prototype package."""

from .render import RenderConfig, build_ffmpeg_command, execute_render

__all__ = ["RenderConfig", "build_ffmpeg_command", "execute_render"]
