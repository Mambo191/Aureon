import { useEffect, useState } from "react"

const InsightPanel = () => {

  const [insight,setInsight] = useState("Loading insight...")

  useEffect(()=>{

    const loadInsight = async () => {

      try {

        const res = await fetch("http://localhost:8000/insight")
        const data = await res.json()

        setInsight(data?.insight || "No insight available")

      } catch {

        setInsight("Insight failed to load")

      }

    }

    loadInsight()
    const interval = setInterval(loadInsight, 60000)

    return () => clearInterval(interval)

  },[])

  const lines = insight.split("\n")

  return(

    <div className="p-4 rounded-xl bg-secondary/40 backdrop-blur-md">

      <h2 className="text-lg font-semibold mb-3">
        🧠 AI Productivity Insight
      </h2>

      <div className="space-y-1 text-sm">

        {lines.map((line,i)=>{

          if(line.includes("INSIGHT"))
            return <div key={i} className="text-yellow-400 font-semibold">{line}</div>

          if(line.includes("METRICS"))
            return <div key={i} className="text-blue-400 font-semibold">{line}</div>

          if(line.includes("STATE"))
            return <div key={i} className="text-purple-400 font-semibold">{line}</div>

          if(line.includes("STATISTICS"))
            return <div key={i} className="text-green-400 font-semibold">{line}</div>

          return <div key={i}>{line}</div>

        })}

      </div>

    </div>

  )

}

export default InsightPanel