import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import ImageTk
from core import load_cbz, decode, export, detect

class Studio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Comic Panel Studio - Desktop Alpha')
        self.geometry('720x620')
        self.minsize(520,430)
        self.pages=[]
        self.boxes=[]
        self.source=''
        self.reference=[]
        root=ttk.Frame(self,padding=20)
        root.pack(fill='both',expand=True)
        ttk.Label(root,text='Comic Panel Studio',font=('Segoe UI',20,'bold')).pack(anchor='w')
        ttk.Label(root,text='CBZ / comic pages to JPEG, PNG and ZIP. Character matching is experimental.').pack(anchor='w',pady=(2,16))
        ttk.Button(root,text='Open CBZ or image files',command=self.open_files).pack(fill='x',pady=4)
        self.loaded=ttk.Label(root,text='No comic loaded')
        self.loaded.pack(anchor='w')
        ttk.Button(root,text='Edit detected panels',command=self.edit_panels).pack(fill='x',pady=4)
        row=ttk.Frame(root)
        row.pack(fill='x',pady=12)
        ttk.Label(row,text='Export:').pack(side='left')
        self.mode=tk.StringVar(value='both')
        ttk.Combobox(row,textvariable=self.mode,values=['both','pages','panels'],state='readonly',width=10).pack(side='left',padx=8)
        ttk.Label(row,text='Format:').pack(side='left')
        self.fmt=tk.StringVar(value='JPEG')
        ttk.Combobox(row,textvariable=self.fmt,values=['JPEG','PNG'],state='readonly',width=8).pack(side='left',padx=8)
        ttk.Label(row,text='JPEG quality:').pack(side='left')
        self.quality=tk.IntVar(value=90)
        ttk.Spinbox(row,from_=70,to=100,textvariable=self.quality,width=5).pack(side='left',padx=8)
        ttk.Separator(root).pack(fill='x',pady=10)
        ttk.Button(root,text='Add character references (front/profile/expressions)',command=self.load_reference).pack(fill='x',pady=4)
        self.ref_label=ttk.Label(root,text='No reference selected')
        self.ref_label.pack(anchor='w')
        opts=ttk.Frame(root)
        opts.pack(fill='x',pady=10)
        ttk.Label(opts,text='Min match score:').pack(side='left')
        self.threshold=tk.DoubleVar(value=.45)
        ttk.Spinbox(opts,from_=0,to=1,increment=.05,textvariable=self.threshold,width=6).pack(side='left',padx=8)
        ttk.Label(opts,text='Max matches:').pack(side='left')
        self.top=tk.IntVar(value=100)
        ttk.Spinbox(opts,from_=1,to=1000,textvariable=self.top,width=6).pack(side='left',padx=8)
        ttk.Label(root,text='Matching:').pack(anchor='w')
        self.engine=tk.StringVar(value='classic')
        ttk.Combobox(root,textvariable=self.engine,values=['classic','semantic'],state='readonly').pack(anchor='w')
        self.go=ttk.Button(root,text='Create ZIP',command=self.create_zip)
        self.go.pack(fill='x',pady=15)
        self.status=tk.StringVar(value='Ready')
        ttk.Label(root,textvariable=self.status,wraplength=610).pack(anchor='w')
        ttk.Label(root,text='Detected panels are automatic. For manual box editing, use the panel editor.\nMatching compares whole panels, not individual character cutouts.',foreground='#666').pack(anchor='w',pady=12)

    def open_files(self):
        paths=filedialog.askopenfilenames(filetypes=[('Comic files','*.cbz *.png *.jpg *.jpeg *.webp'),('All files','*.*')])
        if not paths:
            return
        try:
            pages=[]
            for path in paths:
                if path.lower().endswith('.cbz'):
                    chapter=Path(path).stem
                    pages.extend((f'{chapter}/{n}',im) for n,im in load_cbz(path))
                else:
                    pages.append((Path(path).name,decode(Path(path).read_bytes())))
                if len(pages)>500:
                    raise ValueError('Maximum 500 pages per job')
            self.pages=pages
            self.boxes=[detect(im) for _,im in pages]
            self.source=Path(paths[0]).stem if len(paths)==1 else 'comic_collection'
            self.loaded.config(text=f'{len(pages)} page(s) loaded from {len(paths)} file(s)')
        except Exception as e:
            messagebox.showerror('Import failed',str(e))

    def edit_panels(self):
        if not self.pages:
            return messagebox.showwarning('No comic','Import pages first.')
        PanelEditor(self,self.pages,self.boxes)

    def load_reference(self):
        paths=filedialog.askopenfilenames(filetypes=[('Images','*.png *.jpg *.jpeg *.webp')])
        if not paths:
            return
        try:
            self.reference=[decode(Path(path).read_bytes()) for path in paths[:12]]
            self.ref_label.config(text=f'{len(self.reference)} reference image(s) loaded')
        except Exception as e:
            messagebox.showerror('Reference failed',str(e))

    def create_zip(self):
        if not self.pages:
            return messagebox.showwarning('No comic','Open a CBZ or images first.')
        target=filedialog.asksaveasfilename(defaultextension='.zip',initialfile=self.source+'.zip',filetypes=[('ZIP archive','*.zip')])
        if not target:
            return
        try:
            quality=int(self.quality.get())
            threshold=float(self.threshold.get())
            top=int(self.top.get())
        except Exception:
            return messagebox.showerror('Settings','Check the numeric settings.')
        if not 0<=threshold<=1 or not 1<=top<=1000:
            return messagebox.showerror('Settings','Match score must be 0-1 and max matches 1-1000.')
        self.go.config(state='disabled')
        self.status.set('Processing. Large comics may take a while...')
        def work():
            try:
                count=export(self.pages,target,self.mode.get(),self.fmt.get(),quality,self.reference,threshold,top,self.boxes,self.engine.get())
                self.after(0,lambda:self.finish(f'Saved {count} images to {target}',None))
            except Exception as e:
                self.after(0,lambda err=str(e):self.finish('',err))
        threading.Thread(target=work,daemon=True).start()

    def finish(self,text,error):
        self.go.config(state='normal')
        self.status.set(text or 'Export failed')
        if error:
            messagebox.showerror('Export failed',error)
        else:
            messagebox.showinfo('Finished',text)

class PanelEditor(tk.Toplevel):
    def __init__(self,parent,pages,boxes):
        super().__init__(parent)
        self.title('Manual panel editor')
        self.geometry('1000x760')
        self.pages=pages
        self.boxes=boxes
        self.index=0
        self.selected=None
        self.drag=None
        bar=ttk.Frame(self,padding=8)
        bar.pack(fill='x')
        ttk.Label(bar,text='Page:').pack(side='left')
        self.page=ttk.Combobox(bar,state='readonly',width=32,values=[f'{i+1}: {n}' for i,(n,_) in enumerate(pages)])
        self.page.current(0)
        self.page.pack(side='left')
        self.page.bind('<<ComboboxSelected>>',self.change)
        for label,fn in [('Add panel',self.add),('Delete selected',self.delete),('Re-detect page',self.redetect),('Done',self.destroy)]:
            ttk.Button(bar,text=label,command=fn).pack(side='left',padx=4)
        self.canvas=tk.Canvas(self,bg='#20232b',highlightthickness=0)
        self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Configure>',lambda e:self.draw())
        self.canvas.bind('<Button-1>',self.down)
        self.canvas.bind('<B1-Motion>',self.move)
        self.canvas.bind('<ButtonRelease-1>',self.up)
        ttk.Label(self,text='Click a panel to select. Drag inside to move; drag its bottom-right yellow handle to resize. Changes are used for ZIP exports.',padding=8).pack(anchor='w')
        self.draw()

    def change(self,event=None):
        self.index=self.page.current()
        self.selected=None
        self.draw()

    def coords(self,e):
        return ((e.x-self.ox)/self.scale,(e.y-self.oy)/self.scale)

    def draw(self):
        im=self.pages[self.index][1]
        w,h=im.size
        cw=max(300,self.canvas.winfo_width())
        ch=max(300,self.canvas.winfo_height())
        self.scale=min((cw-30)/w,(ch-30)/h)
        self.ox=(cw-w*self.scale)/2
        self.oy=(ch-h*self.scale)/2
        thumb=im.resize((max(1,int(w*self.scale)),max(1,int(h*self.scale))))
        self.photo=ImageTk.PhotoImage(thumb)
        self.canvas.delete('all')
        self.canvas.create_image(self.ox,self.oy,image=self.photo,anchor='nw')
        for i,b in enumerate(self.boxes[self.index]):
            x1,y1,x2,y2=[self.ox+v*self.scale if k%2==0 else self.oy+v*self.scale for k,v in enumerate(b)]
            color='#ffce54' if i==self.selected else '#42b6ff'
            self.canvas.create_rectangle(x1,y1,x2,y2,outline=color,width=3)
            self.canvas.create_text(x1+8,y1+10,text=str(i+1),fill=color,anchor='w')
            if i==self.selected:
                self.canvas.create_rectangle(x2-7,y2-7,x2+7,y2+7,fill='#ffce54',outline='black')

    def down(self,e):
        x,y=self.coords(e)
        self.selected=None
        self.drag=None
        for i in reversed(range(len(self.boxes[self.index]))):
            b=self.boxes[self.index][i]
            if b[0]<=x<=b[2] and b[1]<=y<=b[3]:
                self.selected=i
                self.drag=(x,y,list(b),'resize' if abs(x-b[2])<14/self.scale and abs(y-b[3])<14/self.scale else 'move')
                break
        self.draw()

    def move(self,e):
        if self.drag is None:
            return
        x,y=self.coords(e)
        sx,sy,b,mode=self.drag
        w,h=self.pages[self.index][1].size
        dx=x-sx
        dy=y-sy
        if mode=='resize':
            new=[b[0],b[1],min(w,max(b[0]+10,b[2]+dx)),min(h,max(b[1]+10,b[3]+dy))]
        else:
            nx=max(0,min(w-(b[2]-b[0]),b[0]+dx))
            ny=max(0,min(h-(b[3]-b[1]),b[1]+dy))
            new=[nx,ny,nx+b[2]-b[0],ny+b[3]-b[1]]
        self.boxes[self.index][self.selected]=[int(v) for v in new]
        self.draw()

    def up(self,e):
        self.drag=None

    def add(self):
        w,h=self.pages[self.index][1].size
        self.boxes[self.index].append([int(w*.25),int(h*.25),int(w*.75),int(h*.75)])
        self.selected=len(self.boxes[self.index])-1
        self.draw()

    def delete(self):
        if self.selected is not None:
            self.boxes[self.index].pop(self.selected)
            self.selected=None
            self.draw()

    def redetect(self):
        self.boxes[self.index]=detect(self.pages[self.index][1])
        self.selected=None
        self.draw()

if __name__=='__main__':
    Studio().mainloop()
