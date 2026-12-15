
from harness.agent import agent_loop

messages = [
    {
        "role": "system",
        "content": "你是一个智能助手，可以使用工具完成任务。"
    }
]


def main():
    while True:
        try:
            user_input = input("User: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        command = user_input.strip().lower()
        if not command:
            continue

        if command in {"q", "exit"}:
            break

        messages.append({
            "role": "user",
            "content": user_input
        })

        answer = agent_loop(messages)

        print(f"Agent: {answer}")


if __name__ == "__main__":
    main()
