"""buggy_calc — database helpers seeded with known bugs."""


def get_user(username):
    query = "SELECT * FROM users WHERE name = '" + username + "'"
    return query


def fetch_user(username):
    try:
        return get_user(username)
    except Exception:
        pass
