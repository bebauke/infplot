from .project import PlotProject, default_line_structure, init_project


def show_line(*args, **kwargs):
    from ._core import show_line as _show_line

    return _show_line(*args, **kwargs)


__all__ = [
    "show_line",
    "PlotProject",
    "init_project",
    "default_line_structure",
]
