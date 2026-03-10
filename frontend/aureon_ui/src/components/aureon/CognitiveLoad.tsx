import { useEffect,useState } from "react"

const CognitiveLoad=()=>{

const [load,setLoad]=useState(0)

useEffect(()=>{

fetch("http://localhost:8000/cognitive_state")
.then(r=>r.json())
.then(d=>{

const v = (d.friction*100)+(100-d.focus*10)
setLoad(Math.min(100,Math.round(v)))

})

},[])

return(

<div>

<div className="text-xs text-muted-foreground mb-1">
Cognitive Load
</div>

<div className="h-3 bg-secondary rounded-full overflow-hidden">

<div
className="h-full bg-primary"
style={{width:`${load}%`}}
/>

</div>

<div className="text-right text-xs mt-1">{load}%</div>

</div>

)

}

export default CognitiveLoad