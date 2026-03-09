import { useEffect, useState } from "react"
import { motion } from "framer-motion"

const AppUsage = () => {

 const [apps,setApps] = useState<any[]>([])

 useEffect(()=>{

   fetch("http://localhost:8000/app_usage")
    .then(r=>r.json())
    .then(setApps)

 },[])

 return (

   <div className="space-y-3">

     {apps.map((app,i)=>(

       <div key={app.name} className="space-y-1">

         <div className="flex justify-between text-sm">
           <span>{app.name}</span>
           <span className="text-xs font-mono">
             {(app.seconds/3600).toFixed(1)}h
           </span>
         </div>

         <div className="h-2 bg-secondary rounded-full overflow-hidden">

           <motion.div
            className="h-full bg-primary"
            initial={{width:0}}
            animate={{width:`${app.percent}%`}}
            transition={{duration:0.8}}
           />

         </div>

       </div>

     ))}

   </div>

 )

}

export default AppUsage