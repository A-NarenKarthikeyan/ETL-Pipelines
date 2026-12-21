
def transform(data):
    rows=[]
    rejected=[]
    for d in data:
        try :
            rows.append((d['id'],
                         d['albumId'],
                         d['title'],
                         d['url'],
                         ))
        except (KeyError,TypeError) as e :
                    rejected.append({"record": d, "error": repr(e)})
    return rows , rejected