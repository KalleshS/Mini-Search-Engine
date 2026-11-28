
from crawler.indexer import get_suggestions

test_index = {
    "machine": {},
    "learning": {},
    "python": {},
    "machinery": {},
    "programming": {}
}

print(get_suggestions("mach", test_index))
print(get_suggestions("py", test_index))
