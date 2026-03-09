import { Brain } from "lucide-react"

interface Props{
 state:string
 confidence:number
}

const CognitiveState = ({state,confidence}:Props)=>{

 const label = state.replaceAll("_"," ")

 const percent = Math.round(confidence*100)

 return(

  <div className="space-y-3">

   <div className="flex items-center gap-2 text-sm text-muted-foreground">
    <Brain className="w-4 h-4"/>
    Cognitive State
   </div>

   <div className="text-lg font-semibold capitalize">
    {label}
   </div>

   <div className="w-full h-2 bg-secondary rounded-full overflow-hidden">

    <div
     className="h-full bg-primary transition-all"
     style={{width:`${percent}%`}}
    />

   </div>

   <div className="text-xs text-muted-foreground">
    confidence {percent}%
   </div>

  </div>

 )

}

export default CognitiveState