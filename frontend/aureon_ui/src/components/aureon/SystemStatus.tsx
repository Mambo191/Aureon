import { useEffect, useState } from "react";

const SystemStatus = () => {

  const [state,setState] = useState("unknown")
  const [confidence,setConfidence] = useState(0)

  useEffect(()=>{

    const load = async()=>{

      const res = await fetch("http://localhost:8000/cognitive_state")
      const data = await res.json()

      setState(data.state)
      setConfidence(data.confidence)

    }

    load()
    const interval = setInterval(load,5000)

    return ()=>clearInterval(interval)

  },[])
  const stateText = state ? state.replace("_"," ") : "Unknown"

  return(

    <div className="space-y-3">

      <div className="flex items-center gap-2">
        <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"/>
        <span className="text-xs text-muted-foreground">
          Aureon Active
        </span>
      </div>

      <div className="text-sm">
        Cognitive State
      </div>

      <div className="text-lg font-semibold">
        {stateText}
      </div>

      <div className="text-xs text-muted-foreground">
        confidence {(confidence*100).toFixed(0)}%
      </div>

    </div>

  )

}

export default SystemStatus