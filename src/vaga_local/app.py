import json
import queue
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import ttk, messagebox

from .collector import collect
from .core import STAGES, Store, canonical_url, data_dir, load_profile, matches


class App:
    def __init__(self, root):
        self.root = root
        self.folder = data_dir()
        self.store = Store(self.folder / "jobs.db")
        self.profile = load_profile(self.folder / "profile.json")
        self.events = queue.Queue()
        self.last_search = 0
        root.title("Vaga Local — monitor de vagas")
        root.geometry("1250x650")
        form = ttk.Frame(root, padding=12)
        form.pack(fill="x")
        self.fields = {}
        for name, label, value in (
            ("query", "Cargo / busca", self.profile["query"]),
            ("location", "Localização", self.profile["location"]),
            ("required", "Todos os termos (vírgulas)", ", ".join(self.profile["required"])),
            ("excluded", "Excluir termos (vírgulas)", ", ".join(self.profile["excluded"]))):
            box = ttk.Frame(form)
            box.pack(side="left", fill="x", expand=True, padx=4)
            ttk.Label(box, text=label).pack(anchor="w")
            var = tk.StringVar(value=value)
            ttk.Entry(box, textvariable=var).pack(fill="x")
            self.fields[name] = var
        self.remote = tk.BooleanVar(value=self.profile["remote"])
        ttk.Checkbutton(form, text="Remoto", variable=self.remote).pack(side="left")
        self.button = ttk.Button(form, text="Buscar agora", command=self.search)
        self.button.pack(side="left", padx=5)
        self.status = tk.StringVar(value="Busca manual • Indeed Brasil • sem IA • dados locais")
        ttk.Label(root, textvariable=self.status, padding=8).pack(fill="x")
        board = ttk.Frame(root, padding=8)
        board.pack(fill="both", expand=True)
        self.lists = []
        for col, stage in enumerate(STAGES):
            board.columnconfigure(col, weight=1, uniform="columns")
            box = ttk.LabelFrame(board, text=stage, padding=5)
            box.grid(row=0, column=col, sticky="nsew", padx=3)
            listing = tk.Listbox(box, exportselection=False, width=22)
            listing.pack(fill="both", expand=True)
            listing.bind("<<ListboxSelect>>", lambda event, i=col: self.select(i))
            listing.bind("<Double-Button-1>", lambda event: self.open_link())
            self.lists.append(listing)
        board.rowconfigure(0, weight=1)
        actions = ttk.Frame(root, padding=8)
        actions.pack(fill="x")
        self.stage = tk.StringVar(value=STAGES[1])
        ttk.Combobox(actions, textvariable=self.stage, values=STAGES,
                     state="readonly").pack(side="left")
        ttk.Button(actions, text="Mover selecionada", command=self.move).pack(side="left", padx=6)
        ttk.Button(actions, text="Abrir anúncio", command=self.open_link).pack(side="left")
        self.detail = tk.Text(root, height=7, wrap="word", state="disabled")
        self.detail.pack(fill="x", padx=12, pady=8)
        self.selected = None
        self.refresh()
        root.after(200, self.poll)

    def refresh(self):
        self.mapping = [[] for _ in STAGES]
        for listing in self.lists:
            listing.delete(0, "end")
        for job in self.store.rows():
            index = STAGES.index(job["stage"])
            self.mapping[index].append(dict(job))
            self.lists[index].insert("end", f'{job["title"]} — {job["company"]}')
        self.selected = None

    def select(self, index):
        selection = self.lists[index].curselection()
        if not selection:
            return
        for other, listing in enumerate(self.lists):
            if other != index:
                listing.selection_clear(0, "end")
        self.selected = self.mapping[index][selection[0]]
        self.detail.config(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("end", self.selected["url"] + "\n\n" + self.selected["description"])
        self.detail.config(state="disabled")

    def move(self):
        if self.selected:
            self.store.move(self.selected["url"], self.stage.get())
            self.refresh()

    def open_link(self):
        if self.selected:
            webbrowser.open(canonical_url(self.selected["url"]))

    def search(self):
        if time.monotonic() - self.last_search < 60:
            messagebox.showinfo("Aguarde", "Espere um minuto entre buscas.")
            return
        profile = {**self.profile, **{k: v.get().strip() for k, v in self.fields.items()},
                   "remote": self.remote.get()}
        for name in ("required", "excluded"):
            profile[name] = [s.strip() for s in profile[name].split(",") if s.strip()]
        if not profile["query"] or not profile["location"]:
            messagebox.showwarning("Perfil", "Preencha cargo e localização.")
            return
        try:
            (self.folder / "profile.json").write_text(
                json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Erro ao salvar perfil", str(exc))
            return
        self.profile = profile
        self.last_search = time.monotonic()
        self.button.config(state="disabled")
        self.status.set("Consultando Indeed… falha de acesso não significa ausência de vagas.")
        def worker():
            try:
                self.events.put(("ok", collect(profile)))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            kind, payload = self.events.get_nowait()
        except queue.Empty:
            pass
        else:
            self.button.config(state="normal")
            if kind == "error":
                self.status.set("Coleta falhou; histórico preservado.")
                messagebox.showerror("Falha na fonte", str(payload))
            else:
                added = accepted = invalid = 0
                for job in payload:
                    if matches(job, self.profile):
                        accepted += 1
                        try:
                            added += self.store.add(job)
                        except ValueError:
                            invalid += 1
                self.refresh()
                self.status.set(f"{len(payload)} coletadas • {accepted} compatíveis com os termos • "
                                f"{added} novas • {invalid} links inválidos. Elegibilidade exige revisão.")
        self.root.after(200, self.poll)


def main():
    root = tk.Tk()
    try:
        App(root)
    except Exception as exc:
        messagebox.showerror("Não foi possível iniciar", str(exc))
        root.destroy()
        return
    root.mainloop()
