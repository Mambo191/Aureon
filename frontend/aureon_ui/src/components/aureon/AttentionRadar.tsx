import { useEffect, useState } from "react"

interface RadarItem{
  name:string
  value:number
}

const AttentionRadar = () => {

  const [data,setData] = useState<RadarItem[]>([])

  useEffect(()=>{

    fetch("http://localhost:8000/attention_radar")
    .then(r=>r.json())
    .then(d=>setData(d?.apps || []))
    .catch(()=>{})

  },[])

  return(

    <div className="space-y-3">

      {data.map((app,i)=>{

        const width = Math.min(100,Math.round(app.value))

        return(

          <div key={i}>

            <div className="flex justify-between text-xs mb-1">

              <span className="text-muted-foreground">
                {app.name}
              </span>

              <span className="font-semibold">
                {width}%
              </span>

            </div>

            <div className="h-2 bg-secondary rounded-full overflow-hidden">

              <div
                className="h-full bg-primary"
                style={{width:`${width}%`}}
              />

            </div>

          </div>

        )

      })}

    </div>

  )

}

export default AttentionRadar