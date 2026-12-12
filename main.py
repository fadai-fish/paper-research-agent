
from harness.agent import agent_loop

messages = [
    {
        "role": "system",
        "content": "你是一个智能助手，可以使用工具完成任务。"
    }
]


def main():
    while True:
        user_input = input("User: ")

        if user_input == "exit":
            break

        messages.append({
            "role": "user",
            "content": user_input
        })

        answer = agent_loop(messages)

        print(f"Agent: {answer}")


if __name__ == "__main__":
    main()
