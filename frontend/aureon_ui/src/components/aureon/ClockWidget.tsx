import { useEffect, useState } from "react";

const ClockWidget = () => {

  const [time, setTime] = useState(new Date());

  useEffect(() => {
    const interval = setInterval(() => {
      setTime(new Date());
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="text-center">

      <div className="text-3xl font-mono">
        {time.toLocaleTimeString()}
      </div>

      <div className="text-xs text-muted-foreground">
        {time.toDateString()}
      </div>

    </div>
  );
};

export default ClockWidget;