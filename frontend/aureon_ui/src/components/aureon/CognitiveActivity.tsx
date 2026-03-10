import { useEffect,useState } from "react"

const CognitiveActivity=()=>{

const [data,setData]=useState({
focus:0,
typing:0,
friction:0
})

useEffect(()=>{

const load=async()=>{

const res=await fetch("http://localhost:8000/system_status")
const d=await res.json()

setData({
focus:Math.round(d.confidence*100),
typing:d.typing_intensity/20,
friction:d.friction_score*100
})

}

load()

const i=setInterval(load,4000)

return()=>clearInterval(i)

},[])

return(

<div className="space-y-4">

<h3 className="text-sm font-semibold">Neural Activity</h3>

{Object.entries(data).map(([k,v])=>(

<div key={k}>

<div className="flex justify-between text-xs mb-1">

<span className="capitalize">{k}</span>

<span>{Math.round(v)}%</span>

</div>

<div className="h-2 bg-secondary rounded-full">

<div
className="h-2 rounded-full bg-primary"
style={{width:`${v}%`}}
/>

</div>

</div>

))}

</div>

)

}

export default CognitiveActivity