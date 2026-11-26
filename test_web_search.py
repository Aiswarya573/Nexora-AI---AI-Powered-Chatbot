
from web_search import search_web, format_search_results

question = input("What do you want to search? ")

results = search_web(question)

print("\nSearch Results:\n")

print(format_search_results(results))
