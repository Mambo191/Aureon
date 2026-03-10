import { motion } from "framer-motion"
import { Activity } from "lucide-react"
import { useEffect,useState } from "react"

interface DynamicIslandProps{
  onClick:()=>void
  isFocused: boolean
}

const DynamicIsland=({onClick, isFocused}:DynamicIslandProps)=>{

const [score,setScore]=useState(0)
const [focused,setFocused]=useState(false)

useEffect(()=>{

const load=async()=>{

try{

const res=await fetch("http://localhost:8000/focus_state")
const data=await res.json()

setScore(data.score)
setFocused(data.focused)

}catch{}

}

load()

const i=setInterval(load,5000)

return()=>clearInterval(i)

},[])

return(

<motion.button
onClick={onClick}
initial={{scale:0,opacity:0}}
animate={{scale:1,opacity:1}}
whileHover={{scale:1.05}}
whileTap={{scale:0.95}}
className="fixed bottom-6 right-6 glass-panel glow-border rounded-2xl px-5 py-3 flex items-center gap-3 cursor-pointer z-50"
>

<div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center">
<Activity className="w-4 h-4 text-primary"/>
</div>

<div className="text-left">

<div className="text-xs font-bold tracking-wider text-gradient-primary">
AUREON
</div>

<div
className="text-[10px] font-medium"
style={{color:focused?"hsl(var(--success))":"hsl(var(--warning))"}}
>

{focused?`Focused • ${score}%`:`Distracted • ${score}%`}

</div>

</div>

</motion.button>

)

}

export default DynamicIsland