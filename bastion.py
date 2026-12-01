"""
BASTION AI
Adaptive Intelligence and Decision Support System
Project: officiallnjb-ai/bastion-ai
"""

import datetime
import json
import os


class BastionAI:
    def __init__(self):
        self.name = "BASTION"
        self.version = "0.1.0"
        self.memory_file = "bastion_memory.json"
        self.memory = self.load_memory()

    def load_memory(self):
        """Load stored information from the memory file."""
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, "r", encoding="utf-8") as file:
                    return json.load(file)
            except (json.JSONDecodeError, OSError):
                return []
        return []

    def save_memory(self):
        """Save BASTION's memory locally."""
        with open(self.memory_file, "w", encoding="utf-8") as file:
            json.dump(self.memory, file, indent=4)

    def remember(self, information):
        """Store information for future sessions."""
        entry = {
            "information": information,
            "timestamp": datetime.datetime.now().isoformat()
        }
        self.memory.append(entry)
        self.save_memory()
        return "Information stored successfully."

    def recall(self):
        """Retrieve stored information."""
        if not self.memory:
            return "My memory is currently empty."
        return self.memory

    def think(self, question):
        """Basic reasoning and response engine."""
        question = question.strip()

        if not question:
            return "Please provide a question or instruction."

        if question.lower() in ["hello", "hi", "hey"]:
            return "Hello. I am BASTION. How can I assist you?"

        if "who are you" in question.lower():
            return (
                "I am BASTION, an adaptive intelligence "
                "and decision-support system."
            )

        if "memory" in question.lower():
            return self.recall()

        return (
            "I have received your request: "
            + question
            + "\nMy reasoning and intelligence modules "
            + "are currently under development."
        )

    def run(self):
        print("=" * 45)
        print(f"{self.name} AI SYSTEM")
        print(f"Version: {self.version}")
        print("Status: ONLINE")
        print("=" * 45)

        while True:
            command = input("\nYou: ").strip()

            if command.lower() in ["exit", "quit", "shutdown"]:
                print("BASTION: System shutting down.")
                break

            if command.lower().startswith("remember "):
                information = command[9:]
                print("BASTION:", self.remember(information))
                continue

            response = self.think(command)
            print("BASTION:", response)


if __name__ == "__main__":
    bastion = BastionAI()
    bastion.run()
