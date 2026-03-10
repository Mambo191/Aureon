import { CheckCircle2, Target, Coffee, Volume2 } from "lucide-react"
import { toast } from "sonner"

const sendCommand = async(cmd:string)=>{

  try{

    await fetch("http://localhost:8000/command",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({command:cmd})
    })

  }catch(e){
    console.error(e)
  }

}

const actions = [

{
label:"Start Focus",
icon:Target,
action:()=>{
sendCommand("start_focus")
toast.success("Focus session started")
}
},

{
label:"Mark Done",
icon:CheckCircle2,
action:()=>{
sendCommand("complete_task")
toast.success("Task marked complete")
}
},

{
label:"Take Break",
icon:Coffee,
action:()=>{
sendCommand("break")
toast.info("Break started")
}
},

{
label:"Mute Alerts",
icon:Volume2,
action:()=>{
sendCommand("mute_alerts")
toast("Alerts muted 30 min")
}
}

]

const QuickActions = () => {

return(

<div className="grid grid-cols-2 gap-2">

{actions.map(a=>{

const Icon=a.icon

return(

<button
key={a.label}
onClick={a.action}
className="flex items-center gap-2 px-3 py-2.5 rounded-lg bg-secondary/60 hover:bg-primary/15 hover:text-primary text-sm text-foreground/70 transition-all duration-200 group"
>

<Icon className="w-4 h-4 group-hover:scale-110 transition-transform"/>

{a.label}

</button>

)

})}

</div>

)

}

export default QuickActions