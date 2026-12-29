import difflib

def diff(base,active,name=None):
    if name and name not in active:raise ValueError("Unknown file")
    return ''.join(''.join(difflib.unified_diff(base.get(k,'').splitlines(True),active[k].splitlines(True),
        'protected/'+k,'draft/'+k,n=4)) for k in ([name] if name else sorted(active))) or 'No differences'

def info(base,active,lost,clip):
    return ("FAILED DRAFT ACTIVE. Working copy protected. READ and REPLACE now target the draft. "
            "Use READ filename first last to verify current draft lines. DIFF filename shows the change. "
            "WORKING filename first last reads the protected version. DISCARD restores it. "
            "One corrective source edit remains on this draft. If it loses any protected passes it will be discarded. "
            "Use REPLACE with no body to delete lines.\nLost checks: "+clip(str(lost),420)+
            "\nWorking to draft diff:\n"+clip(diff(base,active),2600)+"\n")

def decide(drafting,lost):
    if not lost:return 'promote'
    return 'restore' if drafting else 'stage'

def transition(base,active,decision):
    if decision=='promote':return active.copy(),active.copy(),False
    if decision=='restore':return base.copy(),base.copy(),False
    if decision=='stage':return base.copy(),active.copy(),True
    raise ValueError(decision)
