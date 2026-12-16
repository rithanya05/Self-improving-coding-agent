"""tests/fixtures/snippets.py — one buggy snippet per rule."""

BUGGY = {
    "RULE001": "def f():\n    return totla + 1\n",
    "RULE002": "def f(x):\n    return eval(x)\n",
    "RULE003": "try:\n    risky()\nexcept:\n    pass\n",
    "RULE004": "import json\n\nx = 1\n",
    "RULE005": "def f(items=[]):\n    return items\n",
    "RULE006": "import subprocess\n\nsubprocess.run('ls', shell=True)\n",
    "RULE007": "def f():\n    unused = 5\n    return 1\n",
    "RULE008": "def f():\n    return 10 / 0\n",
    "RULE009": "def f(cur, name):\n    cur.execute('SELECT * FROM t WHERE n=' + name)\n",
    "RULE010": "API_KEY = 'sk-live-1234567890abcdef'\n",
    "RULE011": "def f():\n    fh = open('data.txt')\n    return fh.read()\n",
    "RULE012": "try:\n    risky()\nexcept Exception:\n    pass\n",
}

CLEAN = "def add(a, b):\n    return a + b\n"
