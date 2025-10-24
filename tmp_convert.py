from pathlib import Path
from importlib import import_module
mod = import_module('streamlined.convert_io')
for p in Path('data').glob('*.csv'):
    out = Path('streamlined')/ 'output' / (p.stem + '.xlsx')
    print('Converting', p, '->', out)
    mod.csv_to_xlsx(p, out)
print('Done')
