import { useEffect,useState } from "react"

const NeuralTimeline=()=>{

const [events,setEvents]=useState([])

useEffect(()=>{

fetch("http://localhost:8000/cognitive_timeline")
.then(r=>r.json())
.then(d=>setEvents(d.events))

},[])

return(

<div className="space-y-2">

{events.map((e,i)=>(

<div key={i} className="flex justify-between text-xs">

<span className="text-muted-foreground">{e.time}</span>

<span className="font-semibold">{e.state}</span>

</div>

))}

</div>

)

}

export default NeuralTimeline