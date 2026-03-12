const { app, BrowserWindow, ipcMain } = require("electron");

let win;

function createWindow() {

  win = new BrowserWindow({
    width: 1600,
    height: 900,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    resizable: true,
    hasShadow: false,
    backgroundColor: "#00000000",
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    }
  });

  win.loadURL("http://localhost:8080");

  // default = click-through
  win.setIgnoreMouseEvents(true, { forward: true });
}

ipcMain.on("mouse-enter-ui", () => {
  if (win) win.setIgnoreMouseEvents(false);
});

ipcMain.on("mouse-leave-ui", () => {
  if (win) win.setIgnoreMouseEvents(true, { forward: true });
});

app.whenReady().then(createWindow);