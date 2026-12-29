from grade import *
files=seed_files()
files['app.js']=Path('../trial06-pair/A/turn-02/app.js').read_bytes().decode()
d=Path('canary')
d.mkdir()
r=public(files,d)
print(r)
assert r['errors'] and r['passed']<10
