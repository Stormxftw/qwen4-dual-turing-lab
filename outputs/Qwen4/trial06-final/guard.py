import json

def greens(folder):
    passed=set()
    for stem in ('public','deplete','undo'):
        data=json.loads((folder/(stem+'.json')).read_text(encoding='utf8'))
        for group in data['results']:
            for row in group or []:
                if row['ok']:
                    passed.add(stem+'/'+row['what'])
    return passed

def losses(old,new,report):
    lost=sorted(old-new)
    if report['errors']:lost.append('browser error')
    if max(report['width'],report['scroll'])>1280:lost.append('desktop width')
    if report['mobile_width']>390:lost.append('mobile width')
    return lost
