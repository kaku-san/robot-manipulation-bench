"""Prepare an unmodified subset of LitchiCore SPH kernels for a disposable worker."""
from pathlib import Path
import ast, sys
root=Path(sys.argv[1])
src=root/'LitchiSim/src/litchisim/engine/backend/sph.py'
names=['_poly6','_k_density','_k_accel','_k_integrate']
text=src.read_text()
lines=text.splitlines(keepends=True)
parts=['# Subset of LitchiCore sph.py. Other kernels and imports removed. Apache-2.0.\nimport warp as wp\n']
for node in ast.parse(text).body:
    if getattr(node,'name',None) in names:
        parts.append(''.join(lines[node.decorator_list[0].lineno-1:node.end_lineno]))
assert len(parts)==5
Path('sph_subset.py').write_text('\n'.join(parts))
Path('LICENSE').write_bytes((root/'LICENSE').read_bytes())
