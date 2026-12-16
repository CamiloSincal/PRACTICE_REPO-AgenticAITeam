"""Hook PreToolUse del tester: solo le deja escribir dentro de tests/.

Claude Code nos pasa por la entrada estándar un JSON con la herramienta que
se va a usar. Si salimos con código 2, la acción se bloquea y lo que
escribamos en stderr le llega al agente como explicación.
"""

import json
import os
import sys

data = json.load(sys.stdin)
path = data.get("tool_input", {}).get("file_path", "")

root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
relative_path = os.path.relpath(os.path.abspath(path), os.path.abspath(root))

if relative_path.split(os.sep)[0] != "tests":
    print(
        f"Bloqueado por el hook: el tester solo puede escribir en tests/ "
        f"y ha intentado escribir en {relative_path}. Explica el fallo en vez de arreglarlo.",
        file=sys.stderr,
    )
    sys.exit(2)

sys.exit(0)