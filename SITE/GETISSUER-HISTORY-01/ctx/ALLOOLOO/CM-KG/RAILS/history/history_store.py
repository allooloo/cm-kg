r"""history_store.py — GETISSUER-HISTORY-01: the market store for the history readers (in the job: the key job_node hands over as STORE_KEY; on the console:
the estate's store helper, key in memory only). put() writes beside (never overwrites)."""
import os, sys, json
def container(cc):
    from azure.storage.blob import BlobServiceClient
    sa = os.environ.get('STORAGE_ACCOUNT') or f'allooloocmkg{cc}pond'
    if os.environ.get('STORE_KEY'): return BlobServiceClient(f'https://{sa}.blob.core.windows.net', credential=os.environ['STORE_KEY']).get_container_client(os.environ.get('STORAGE_CONTAINER', 'pond'))
    sys.path.insert(0, r'C:\ALLOOLOO\SITE\GETISSUER-PAGES-01'); import az as _az
    s = _az.pond_stores()[cc]; return _az.container(s['account'], s['rg'], os.environ.get('STORAGE_CONTAINER', 'pond'))
def gj(C, name):
    try: return json.loads(C.get_blob_client(name).download_blob().readall())
    except Exception: return None
def stream(C, name):
    buf = b''
    for ch in C.get_blob_client(name).download_blob(max_concurrency=4).chunks():
        buf += ch; *ls, buf = buf.split(b'\n')
        for l in ls:
            if l.strip(): yield json.loads(l)
    if buf.strip(): yield json.loads(buf)
def put(C, name, data, ct='application/json'):
    from azure.storage.blob import ContentSettings
    C.upload_blob(name, data, overwrite=False, content_settings=ContentSettings(content_type=ct)); return name
def put_mutable(C, name, data, ct='application/json'):
    """a landing that is a reading of a live page (re-read each run): rewritten in place"""
    from azure.storage.blob import ContentSettings
    C.upload_blob(name, data, overwrite=True, content_settings=ContentSettings(content_type=ct)); return name
