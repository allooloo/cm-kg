r"""patch_image_loader.py — the FIX-01 loader change applied to the loader the ch and kr rail images carry (md5 1af21435…), which lacks the disk's one AZURE-01 line
(events joined on the alt tab name; never rolled to these images). The layer ships the FIX-01 change only. Writes fix01\new-load_nodes.py."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
src = open(os.path.join(H, 'img-ch-load_nodes.py'), encoding='utf-8').read()
exec_ns = {}; code = open(os.path.join(H, 'patch_loader.py'), encoding='utf-8').read()
pairs_src = code.split("edit('load_nodes.py', ")[1].split("\nedit('door_gate.py'")[0].rstrip().rstrip(')')
pairs = eval(pairs_src)
for a, b in pairs:
    assert src.count(a) == 1, (src.count(a), a[:80]); src = src.replace(a, b, 1)
open(os.path.join(H, 'new-load_nodes.py'), 'w', encoding='utf-8', newline='\n').write(src); print('new-load_nodes.py:', len(pairs), 'edits on the image file')
