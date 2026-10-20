"""Issue #233: official_pass_pct must accept only one plain percentage."""
import ast, re, sys, pathlib
src = pathlib.Path(__file__).resolve().parent.parent.joinpath('site', 'build.py').read_text()
fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'official_pass_pct')
ns = {'re': re}; exec(compile(ast.Module([fn], []), 'build.py', 'exec'), ns)
f = ns['official_pass_pct']
cases = [('60 percent', 60), ('70%', 70), ('75 percent on each part', 75), ('65 percent', 65),
         ('70 on a scaled score', None), ('75 (scaled)', None), ('', None), (None, None),
         ('70 percent on the general part and 70 percent on the state part', None),
         ('Life 70 percent, Health 65 percent', None), ('You must answer 40 questions correctly', None),
         ('150 percent', None), ('20 percent', None), ('70 percent scaled score', None)]
bad = [(t, f(t), w) for t, w in cases if f(t) != w]
for t, got, w in bad: print('FAIL', repr(t), got, 'expected', w)
print('official_pass_pct: %d cases, %d failed' % (len(cases), len(bad)))
sys.exit(1 if bad else 0)
