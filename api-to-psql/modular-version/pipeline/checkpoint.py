import json
from pipeline import config
def read_checkpoint():
    if config.CHECKPOINT_FILE.exists():
        with open(config.CHECKPOINT_FILE,'r') as f:
            return json.load(f)['last_page']
    return 0
def write_checkpoint(page):
    with open(config.CHECKPOINT_FILE,'w') as f:
        json.dump({'last_page':page},f)
    # if page == 25:
    #    raise RuntimeError("simulated crash")

def clear_checkpoint():
    config.CHECKPOINT_FILE.unlink(missing_ok=True)

def write_rejected(page,rejected):
    with open(config.REJECTED_FILE,'a') as f :
            for r in rejected :
                f.write(json.dumps({"page":page,**r})+"\n")
                