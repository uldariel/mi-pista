"""A tiny in-memory GitHub API, enough for the app's sync code.

Implements the endpoints the app calls on one repository: repo info,
raw file reads through /contents, and the Git Data API (blobs, trees,
commits, refs) used to write a commit.
"""
import base64
import hashlib
import json
from urllib.parse import unquote, urlparse


class FakeGitHub:
    def __init__(self, owner='uldariel', repo='mi-pista-videos', token='test-token', private=True, files=None):
        self.owner, self.repo, self.token, self.private = owner, repo, token, private
        self.objs = {}
        tree = {path: self._blob(data) for path, data in (files or {'README.md': b'# test\n'}).items()}
        self.head = self._commit(self._tree(tree), None)
        self.commits = 0

    # ---- object store ----
    def _blob(self, data):
        sha = hashlib.sha1(b'blob' + data).hexdigest()
        self.objs[sha] = data
        return sha

    def _tree(self, entries):
        sha = hashlib.sha1(json.dumps(entries, sort_keys=True).encode()).hexdigest()
        self.objs[sha] = dict(entries)
        return sha

    def _commit(self, tree, parent):
        sha = hashlib.sha1(f'{tree}{parent}{len(self.objs)}'.encode()).hexdigest()
        self.objs[sha] = {'tree': tree, 'parent': parent}
        return sha

    # ---- helpers for assertions ----
    def files(self):
        return self.objs[self.objs[self.head]['tree']]

    def read(self, path):
        return self.objs[self.files()[path]]

    def data(self):
        return json.loads(self.read('data.json')) if 'data.json' in self.files() else None

    # ---- request handler for Playwright's context.route ----
    def handle(self, route):
        req = route.request
        path = urlparse(req.url).path
        method = req.method

        def reply(obj, status=200):
            route.fulfill(status=status, body=json.dumps(obj), content_type='application/json')

        if req.headers.get('authorization') != 'Bearer ' + self.token:
            return reply({'message': 'Bad credentials'}, 401)
        prefix = f'/repos/{self.owner}/{self.repo}'
        if not path.startswith(prefix):
            return reply({'message': 'Not Found'}, 404)
        p = path[len(prefix):]
        files = self.files()

        if p == '' and method == 'GET':
            return reply({'private': self.private, 'default_branch': 'main', 'permissions': {'push': True}})
        if p.startswith('/contents/') and method == 'GET':
            f = unquote(p[len('/contents/'):])
            if f not in files:
                return reply({'message': 'Not Found'}, 404)
            return route.fulfill(status=200, body=self.objs[files[f]], content_type='application/octet-stream')
        if p == '/git/blobs' and method == 'POST':
            body = json.loads(req.post_data)
            return reply({'sha': self._blob(base64.b64decode(body['content']))}, 201)
        if p == '/git/ref/heads/main':
            return reply({'object': {'sha': self.head}})
        if p.startswith('/git/commits/') and method == 'GET':
            return reply({'tree': {'sha': self.objs[p.rsplit('/', 1)[1]]['tree']}})
        if p == '/git/trees' and method == 'POST':
            body = json.loads(req.post_data)
            entries = dict(self.objs[body['base_tree']])
            for e in body['tree']:
                if e['sha'] is None:
                    entries.pop(e['path'], None)
                else:
                    entries[e['path']] = e['sha']
            return reply({'sha': self._tree(entries)}, 201)
        if p == '/git/commits' and method == 'POST':
            body = json.loads(req.post_data)
            return reply({'sha': self._commit(body['tree'], body['parents'][0])}, 201)
        if p == '/git/refs/heads/main' and method == 'PATCH':
            sha = json.loads(req.post_data)['sha']
            if self.objs[sha]['parent'] != self.head:
                return reply({'message': 'Update is not a fast forward'}, 422)
            self.head = sha
            self.commits += 1
            return reply({})
        return reply({'message': 'Not Found'}, 404)
