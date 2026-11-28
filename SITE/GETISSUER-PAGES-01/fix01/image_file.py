r"""image_file.py — read one file out of an image in the estate registry (newest layer first). Read only. Trap kept: the blob GET redirects to storage; the Bearer
header is dropped on the redirect. Usage: image_file.py <repo>@sha256:<digest> <path in image> <out file>"""
import io, json, sys, tarfile, gzip, urllib.request, os
sys.path.insert(0, r'C:\ALLOOLOO\SITE\COUNTERPARTY-01'); from fill_job import az
ref, path, out = sys.argv[1], sys.argv[2].lstrip('/'), sys.argv[3]; repo, dig = ref.split('@')
tok = az('acr', 'login', '-n', 'allooloocmkg', '--expose-token', '--query', 'accessToken')
# exchange the ACR refresh token for a registry access token
data = f'grant_type=refresh_token&service=allooloocmkg.azurecr.io&scope=repository:{repo}:pull&refresh_token={tok}'.encode()
at = json.load(urllib.request.urlopen(urllib.request.Request('https://allooloocmkg.azurecr.io/oauth2/token', data=data, headers={'Content-Type': 'application/x-www-form-urlencoded'})))['access_token']
H = {'Authorization': 'Bearer ' + at, 'Accept': 'application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json'}
man = json.load(urllib.request.urlopen(urllib.request.Request(f'https://allooloocmkg.azurecr.io/v2/{repo}/manifests/{dig}', headers=H)))
class NoAuthRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl): return urllib.request.Request(newurl)
op = urllib.request.build_opener(NoAuthRedirect)
for L in reversed(man['layers']):
    b = op.open(urllib.request.Request(f"https://allooloocmkg.azurecr.io/v2/{repo}/blobs/{L['digest']}", headers={'Authorization': 'Bearer ' + at})).read()
    try: tf = tarfile.open(fileobj=io.BytesIO(b), mode='r:*')
    except Exception: continue
    for m in tf.getmembers():
        if m.name.lstrip('./') == path and m.isfile():
            open(out, 'wb').write(tf.extractfile(m).read()); print('found in layer', L['digest'][:19], m.size, 'bytes ->', out); sys.exit(0)
print('not found'); sys.exit(1)
