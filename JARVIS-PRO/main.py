import tkinter as tk
from tkinter import ttk
from jarvis.assistant import JarvisAssistant

def main():
    root = tk.Tk()
    app = JarvisAssistant(root)
    root.mainloop()

if __name__ == "__main__":
    main()
