import { useState, useEffect, useRef } from "react"
import { Play, Pause, RotateCcw } from "lucide-react"

const presets = [
  { name: "Focus", seconds: 25 * 60 },
  { name: "Deep", seconds: 50 * 60 },
  { name: "Break", seconds: 5 * 60 }
]

const FocusTimer = () => {

  const [mode,setMode] = useState("timer")
  const [seconds,setSeconds] = useState(presets[0].seconds)
  const [running,setRunning] = useState(false)

  const intervalRef = useRef<any>(null)

  useEffect(()=>{

    if(running){

      intervalRef.current = setInterval(()=>{
        setSeconds(s=>s-1)
      },1000)

    }

    return ()=>clearInterval(intervalRef.current)

  },[running])

  useEffect(()=>{

    if(seconds<=0 && running){

      setRunning(false)

      const audio = new Audio("/alarm.mp3")
      audio.play()

    }

  },[seconds,running])

  const reset = () => {
    setRunning(false)
    setSeconds(presets[0].seconds)
  }

  const mm = String(Math.floor(seconds/60)).padStart(2,"0")
  const ss = String(seconds%60).padStart(2,"0")

  return(

    <div className="flex flex-col gap-4 items-center">

      <div className="flex gap-2 text-xs">

        {presets.map(p=>(
          <button
            key={p.name}
            onClick={()=>{
              setSeconds(p.seconds)
              setRunning(false)
            }}
            className="px-2 py-1 bg-secondary rounded"
          >
            {p.name}
          </button>
        ))}

      </div>

      <div className="text-4xl font-mono">
        {mm}:{ss}
      </div>

      <div className="flex gap-2">

        <button
          onClick={()=>setRunning(!running)}
          className="px-4 py-2 bg-primary/20 rounded"
        >
          {running ? <Pause/> : <Play/>}
        </button>

        <button
          onClick={reset}
          className="px-4 py-2 bg-secondary rounded"
        >
          <RotateCcw/>
        </button>

      </div>

    </div>

  )

}

export default FocusTimer