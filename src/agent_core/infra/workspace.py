from pathlib import Path


class Workspace:

    def __init__(self, root: str | Path = 'lab'):
        self.root = Path(root).resolve()

    def resolve(self, path: str) -> Path:
        resolved_path = (self.root / path).resolve()

        if not resolved_path.is_relative_to(self.root):
            raise ValueError(
                f'Path is outside the workspace: {path}'
            )

        return resolved_path