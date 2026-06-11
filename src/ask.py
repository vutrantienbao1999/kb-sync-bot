import sys

from src.factory import get_provider


def ask(question: str) -> None:
    provider = get_provider()
    answer, urls = provider.answer(question)
    print("\n=== OptiBot answer ===")
    print(answer)
    print("\n=== Cited Article URLs ===")
    for u in urls:
        print(f"- {u}")


if __name__ == "__main__":
    ask(" ".join(sys.argv[1:]))
