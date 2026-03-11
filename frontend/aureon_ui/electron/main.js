const {app,BrowserWindow} = require("electron")

function createWindow(){

const win = new BrowserWindow({

width:1600,
height:900,

alwaysOnTop:true,
frame:false,
transparent:true,

webPreferences:{
nodeIntegration:true
}

})

win.loadURL("http://localhost:8080")

}

app.whenReady().then(createWindow)