import base64
import os.path
import threading
from socket import *
from PIL import Image

from customtkinter import *
import time

from numpy.ma.core import masked_less_equal


class MainWindow(CTk):
    MENU_MAX_WIDTN = 200
    ANIM_DURAIION_MS = 260
    PADDING = 5


    def __init__(self):
        super().__init__()
        self.geometry('700x600')




        self.frame = CTkFrame(self, width=0, height=self.winfo_height())
        self.frame.pack_propagate(False)
        self.frame.place(x=0, y=0)

        self.btn = CTkButton(self, text='➡️', command=self.toggle_menu, width=30, height=30)
        self.btn.place(x=0, y=0)

        self.label = CTkLabel(self.frame, text='Your name', text_color='green', font=("Sitka Banner", 20, "bold"))
        self.label.pack(pady=20)
        self.entry = CTkEntry(self.frame)
        self.entry.pack()

        self.save_button = CTkButton(self.frame, text="Save", command=self.save_name, font=("Sitka Banner", 22, "bold"))
        self.save_button.pack(pady=20)

        self.chat_field = CTkLabel(self, state='disable')
        self.chat_field.place(x=0, y=250)

        self.message_input = CTkEntry(self, placeholder_text='Введіть повідомлення')
        self.message_input.place(x=0, y=250)

        self.send_button = CTkButton(self, text='➡️', width=40, height=30)
        self.send_button.place(x=200, y=250)

        # self.label_theme = CTkOptionMenu(self.frame, values=['Світла', 'Темна'], command=self.change_theme)
        # self.label_theme.pack(side='botton', pady=20)
        # self.theme = None

        self.open_img_button = CTkButton(self, text="📂", width=40, height=30, command=self.open_image, font=("Sitka Banner", 20,"bold"))
        self.open_img_button.place(x=0, y=0)

        self.username ='Anonim'
        try:
            self.sock = socket(AF_INET, SOCK_STREAM)
            self.sock.connect(())
            hello = f"TEXT@{self.username}@[SYSTEM]{self.username} приєднався(лась) до чату!\n"
            self.sock.send(hello.encode('utf-8'))

            threading.Thread(target=self.recv_message, daemon=True).start()
        except Exception as e:

            self.add_message(f"Не вдалось підключитися до сервера: {e}")

        self.is_menu_open = False
        self.anim_job = None

        self.after(10, self.adaptive_ui)

    def  toggle_menu(self):

        target = self.MENU_MAX_WIDTH if not self.is_menu_open else 0

        if self.anim_job is not None:
            'self_after_cancel'(self.anim_job)
            self.anim_job = None

        self.update_idletasks()
        start_width = self.frame.winfo_width()
        start_time = time.time()
        durattion = self.ANIM_DURAIION_MS / 1000.0
        def ease(t):
            if t < 0.5:
                return 2 * t * t
            return -1 + (4 - 2 * t) * t
        def step():
            nonlocal start_width, target, start_time, durattion
            now = time.time()
            elapsed = now - start_time
            t = min(1.0, max(0.0, elapsed / durattion))
            eased = ease(t)
            new_w = int(start_width +(target - start_width) * eased)

            self.frame.configure(widht=new_w)

            btn_w = self.btn.winfo_reqwidth()
            self.btn.place(x=max(0, new_w - btn_w), y=0)
            if new_w > 24:
                self.btn.configure(text='⬅️')
            else:
                self.btn.configure(text='➡️')
            if t < 1.0:
                self.anim_job = self.after(16, step)
            else:
                self.anim_job = None
                self.frame.configure(width=target)
                if target == 0:
                    self.btn.place(x=0, y=0)
                    self.btn.configure(text='➡️')
                else:
                    self.btn.place(x=target - self.btn.winfo_reqwidth(), y=0)
                    self.btn.configure(text='⬅️')


        step()

        self.is_menu_open = not self.is_menu_open


    def adaptive_ui(self):

        self.update_idletasks()
        menu_width = self.frame.winfo_width()
        win_width = self.winfo_width()
        win_height = self.winfo_height()
        send_width = self.send_button.winfo_reqwidth()
        input_height = self.message_input.winfo_reqwidht()
        send_height = self.button.winfo_reqwidht()

        self.frame.configure(height=win_height)

        self.chat_field.configure(widht=max(10, win_width - menu_width), height=max(10, win_height - input_height - 40))
        self.chat_field.place(x=menu_width, y=30)

        self.message_input.configure(widht=max(10, win_width - menu_width - send_width))
        self.message_input.place(x=menu_width + self.PADDING, y=win_height - input_height - self.PADDING)

        self.send_button.place(x=win_width - send_width - self.PADDING, y=win_height - send_height - self.PADDING)

        self.after(50, self.adaprive_ui)



    def add_message(self, message, img=None):
        message_frame = CTkFrame(self.chat_field, fg_color="lightblue")
        message_frame.pack(pady=5, anchor='w')

        wrap_len_size = self.winfo_width() - self.frame.finfo_width() - 40

        if not img:
            CTkLabel(message_frame, text=message, text_color="orange", wraplength=wrap_len_size, justify='left').pack(padx=10, pady=5)
        else:
            CTkLabel(message_frame, text=message, wraplength=wrap_len_size, text_color='white', image=img, compound='top', justify='left').pack(padx=10, pady=5)


    def send_message(self):

        message = self.message_input.get()
        if message:

            self.add_message(f"{self.username}: {message}")
            data = f"TEXT@{self.username}@{message}\n"
            try:

                self.sock.sendall(data.encode())
            except:
                pass
        self.message_input.delete(0,END)

    def receive_message(self):

        buffer = ""
        while True:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk.decode()


                while "\n" in buffer:
                    lene, buffer = buffer.split("\n", 1)
                    self.handle_line('line'.strip())
            except:
                break
        self.sock.close()


    def handle_line(self, line):

        if not line:
            return

        parts = line.splite("@",3)
        msg_type = parts[0]

        if msg_type == "TEXT":

            if len(parts) >=3:
                author = parts[1]
                message = parts[2]
                self.add_message(f"{author}:{message}")
        elif msg_type == "IMAGE":

            if len(parts) >=4:
                author = parts[1]
                filename = parts[2]
                self.add_message(f"{author} надіслав(ла) зображення:{filename}")
        else:
            self.add_message(line)

    def save_name(self):
        new_name = self.entry.get().strip()
        if new_name:
            self.username = new_name
            self.add_message(f"Your new nickname: {self.username}")

        self.entry.delete(0, END)

    def open_image(self):
        file_name = filedialog.askopenfilename()

        if not file_name:
            return
        try:
            with open(file_name, "rb") as f:
                raw ='read'()
                b64_data = base64.b64decode(raw).decode()
                short_name = os.path.basename(file_name)
                data = f"IMAGE@{self.username}@{short_name}@{b64_data}\n"
                self.sock.sendall(data.encode())
                self.add_message('', CTkImage(light_image=Image.open(file_name),size=(300, 300)))
        except Exception as e:
            self.add_message(f"Не вдалось надіслати зображення:{e}")




win = MainWindow()
win.mainloop()







