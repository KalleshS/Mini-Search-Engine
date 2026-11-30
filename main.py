
import math

from database.search_history import (
    create_history_table,
    save_search,
    get_search_history,
    clear_search_history
)

from crawler.engine import crawl
from crawler.indexer import (
    build_index,
    search,
    display_results,
    get_suggestions,
    sort_results
)

from prompt_toolkit import PromptSession
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.shortcuts import CompleteStyle

from database.db import create_table, insert_page, get_all_pages
from crawler.index_cache import save_index, load_index


# ==========================================
# SEARCH AUTOCOMPLETE
# ==========================================

class SearchCompleter(Completer):

    def get_completions(self, document, complete_event):

        text = document.text_before_cursor
        words = text.split()

        if not words:
            return

        prefix = words[-1]

        if prefix.upper() in ("AND", "OR"):
            return

        suggestions = get_suggestions(
            prefix,
            inverted_index,
            limit=5
        )

        for suggestion in suggestions:

            yield Completion(
                suggestion,
                start_position=-len(prefix)
            )


# ==========================================
# PAGINATION FUNCTION
# ==========================================

def display_paginated_results(results, query, page_size=5):

    if not results:
        print("\nNo matching webpages found.")
        return

    total_results = len(results)
    total_pages = math.ceil(total_results / page_size)

    current_page = 1

    while True:

        start = (current_page - 1) * page_size
        end = start + page_size

        print(f"\n========== PAGE {current_page}/{total_pages} ==========")

        display_results(results[start:end], query)

        print(f"\nTotal results: {total_results}")

        if total_pages == 1:
            break

        print("\nOptions:")
        print("n - Next page")
        print("p - Previous page")
        print("q - Back to search")

        choice = input("Enter choice: ").lower().strip()

        if choice == "n":

            if current_page < total_pages:
                current_page += 1
            else:
                print("You are already on the last page.")

        elif choice == "p":

            if current_page > 1:
                current_page -= 1
            else:
                print("You are already on the first page.")

        elif choice == "q":
            break

        else:
            print("Invalid choice. Try again.")


# ==========================================
# MINI SEARCH ENGINE
# ==========================================

if __name__ == "__main__":

    seed_url = "https://www.python.org"

    # ======================================
    # STEP 1: INITIALIZE DATABASE
    # ======================================

    print("\nInitializing SQLite Database...")

    create_table()
    create_history_table()

    # ======================================
    # STEP 2: LOAD STORED WEBPAGES
    # ======================================

    print("\nChecking SQLite Database...")

    stored_pages = get_all_pages()

    crawled_pages = {}

    for page in stored_pages:

        url = page[1]
        title = page[2]
        content = page[3]

        crawled_pages[url] = {
            "title": title,
            "content": content,
            "links": []
        }

    # ======================================
    # STEP 3: CRAWL IF DATABASE IS EMPTY
    # ======================================

    if not crawled_pages:

        print("\nNo saved webpages found.")
        print("\nStarting Web Crawler...\n")

        crawled_pages = crawl(
            seed_url=seed_url,
            max_workers=4,
            max_pages=10
        )

        print("\nSaving webpages to SQLite...")

        for url, data in crawled_pages.items():

            insert_page(
                url,
                data["title"],
                data["content"]
            )

    else:

        print("Loading previously stored webpages...")
        print("Total webpages loaded:", len(crawled_pages))

    # ======================================
    # STEP 4: REBUILD INDEX FUNCTION
    # ======================================

    def rebuild_index():

        global inverted_index
        global documents
        global document_frequency
        global total_documents

        print("\nBuilding Inverted Index...")

        (
            inverted_index,
            documents,
            document_frequency,
            total_documents
        ) = build_index(crawled_pages)

        save_index(
            inverted_index,
            documents,
            document_frequency,
            total_documents
        )

        print("Indexing completed!")
        print("Total indexed documents:", len(documents))
        print("Total unique words:", len(inverted_index))

    # ======================================
    # STEP 5: LOAD INDEX CACHE
    # ======================================

    print("\nChecking Search Index Cache...")

    cached_index = load_index()

    if cached_index is not None:

        (
            inverted_index,
            documents,
            document_frequency,
            total_documents
        ) = cached_index

        print("Search index loaded from cache!")

        print("Total indexed documents:", len(documents))
        print("Total unique words:", len(inverted_index))

    else:

        print("No valid search index cache found.")

        rebuild_index()

    # ======================================
    # AUTOCOMPLETE SESSION
    # ======================================

    session = PromptSession(
        completer=SearchCompleter(),
        complete_while_typing=True,
        complete_style=CompleteStyle.COLUMN
    )

    # Default sorting preference
    sort_by = "relevance"

    # ======================================
    # STEP 6: SEARCH AND REFRESH LOOP
    # ======================================

    while True:

        query = session.prompt(
            "\nEnter search query (or type refresh / exit): "
        ).strip()

        # EXIT
        if query.lower() == "exit":

            print("Search engine closed.")
            break

        # SEARCH HISTORY
        elif query.lower() == "history":

            history = get_search_history()

            print("\n========== SEARCH HISTORY ==========")

            if not history:
                print("No previous searches found.")

            else:
                for i, item in enumerate(history, start=1):
                    print(f"{i}. {item[0]} ({item[1]})")

        # CLEAR SEARCH HISTORY
        elif query.lower() == "clear-history":

            clear_search_history()

            print("\nSearch history cleared successfully!")

        # SORTING OPTIONS
        elif query.lower() == "sort":

            print("\n========== SORT SEARCH RESULTS ==========")
            print("1 - Relevance")
            print("2 - Alphabetical")

            choice = session.prompt(
                "Choose sorting option: "
            ).strip()

            if choice == "1":

                sort_by = "relevance"
                print("Sorting set to relevance.")

            elif choice == "2":

                sort_by = "alphabetical"
                print("Sorting set to alphabetical.")

            else:

                print("Invalid sorting option.")

        # REFRESH
        elif query.lower() == "refresh":

            print("\nRefreshing webpages...")

            new_pages = crawl(
                seed_url=seed_url,
                max_workers=4,
                max_pages=10
            )

            print("\nUpdating SQLite Database...")

            for url, data in new_pages.items():

                insert_page(
                    url,
                    data["title"],
                    data["content"]
                )

            # Reload all webpages from database
            crawled_pages.clear()

            for page in get_all_pages():

                url = page[1]
                title = page[2]
                content = page[3]

                crawled_pages[url] = {
                    "title": title,
                    "content": content,
                    "links": []
                }

            print("Database updated!")
            print("Total webpages:", len(crawled_pages))

            # Rebuild and save updated index
            rebuild_index()

            print("\nRefresh completed!")

        # SEARCH
        else:

            if query:

                save_search(query)

                print("\nSearching for:", query)

                results = search(
                    query,
                    inverted_index,
                    documents,
                    document_frequency,
                    total_documents
                )

                print("Results found:", len(results))

                # Apply selected sorting preference
                results = sort_results(results, sort_by)

                display_paginated_results(results, query)
