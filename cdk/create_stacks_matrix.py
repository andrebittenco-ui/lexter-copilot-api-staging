import json


def create_matrix():
    names = ["main", "front", "db", "qa", "jobs"]
    return '::set-output name=matrix::{"names":%s}' % json.dumps(names)


print(create_matrix())
