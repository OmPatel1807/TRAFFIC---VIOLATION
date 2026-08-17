import React, { useState, useRef, useEffect } from "react";
import { 
  UploadCloud, 
  Image as ImageIcon, 
  Cpu, 
  RefreshCw, 
  Activity, 
  FileText, 
  Sliders, 
  Palette,
  Car,
  Bike,
  Truck,
  Bus,
  AlertCircle,
  MapPin,
  TrendingUp,
  Clock,
  ShieldAlert,
  Zap,
  Fingerprint,
  Database,
  Copy,
  Check
} from "lucide-react";

// Custom inline SVG Icon for Auto-rickshaws
const RickshawIcon = ({ size = 20, ...props }) => (
  <svg 
    viewBox="0 0 24 24" 
    width={size} 
    height={size} 
    stroke="currentColor" 
    strokeWidth="2" 
    fill="none" 
    strokeLinecap="round" 
    strokeLinejoin="round" 
    {...props}
  >
    <path d="M3 17h12l3-6H7L3 17z" />
    <path d="M7 11V7h5v4" />
    <path d="M12 7l4 4" />
    <circle cx="5" cy="18" r="2" />
    <circle cx="13" cy="18" r="2" />
    <circle cx="19" cy="18" r="1.5" />
    <path d="M19 16.5V13l-4-2" />
    <path d="M14 11h2" />
  </svg>
);

// High-Fidelity Tactical Traffic Heatmap Component with particle simulator
function TrafficHeatmap({ level }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let animationId;
    let frame = 0;

    class VehicleParticle {
      constructor(roadType) {
        this.roadType = roadType;
        this.reset();
        this.progress = Math.random();
      }

      reset() {
        this.progress = 0;
        this.speed = 0.003 + Math.random() * 0.005;
        this.color = Math.random() > 0.4 ? "rgba(14, 165, 233, 0.85)" : "rgba(16, 185, 129, 0.85)";
        if (this.roadType === 'nh-8' && level === 'High') {
          this.color = "rgba(239, 68, 68, 0.9)";
          this.speed *= 0.4;
        } else if (this.roadType === 'station' && level === 'High') {
          this.color = "rgba(234, 179, 8, 0.85)";
          this.speed *= 0.6;
        }
      }

      update() {
        this.progress += this.speed;
        if (this.progress >= 1) {
          this.reset();
        }
      }

      draw() {
        let x = 0, y = 0;
        
        if (this.roadType === 'nh-8') {
          x = 160;
          y = 10 + this.progress * 200;
        } else if (this.roadType === 'station') {
          x = 10 + this.progress * 300;
          y = 110;
        } else if (this.roadType === 'sector-link') {
          x = 20 + this.progress * 140;
          y = 30 + this.progress * 80;
        } else if (this.roadType === 'bypass') {
          const angle = this.progress * Math.PI * 2;
          x = 160 + Math.cos(angle) * 75;
          y = 110 + Math.sin(angle) * 75;
        }

        ctx.beginPath();
        ctx.arc(x, y, 3, 0, Math.PI * 2);
        ctx.fillStyle = this.color;
        ctx.shadowColor = this.color;
        ctx.shadowBlur = 6;
        ctx.fill();
        ctx.shadowBlur = 0;
      }
    }

    const particles = [
      new VehicleParticle('nh-8'),
      new VehicleParticle('nh-8'),
      new VehicleParticle('nh-8'),
      new VehicleParticle('station'),
      new VehicleParticle('station'),
      new VehicleParticle('station'),
      new VehicleParticle('sector-link'),
      new VehicleParticle('sector-link'),
      new VehicleParticle('bypass'),
      new VehicleParticle('bypass'),
      new VehicleParticle('bypass'),
    ];

    const draw = () => {
      frame++;
      
      // Clear
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Background
      ctx.fillStyle = "#030712";
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      // Radar scan circle outline
      ctx.strokeStyle = "rgba(14, 165, 233, 0.05)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(160, 110, 95, 0, Math.PI * 2);
      ctx.stroke();

      // Grid lines
      ctx.strokeStyle = "rgba(14, 165, 233, 0.03)";
      ctx.lineWidth = 1;
      const step = 20;
      for (let x = 0; x < canvas.width; x += step) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
      }
      for (let y = 0; y < canvas.height; y += step) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(canvas.width, y); ctx.stroke();
      }

      // Blinking grid intersection nodes
      ctx.fillStyle = "rgba(14, 165, 233, 0.4)";
      const nodes = [[40, 40], [280, 40], [40, 180], [280, 180]];
      nodes.forEach(([nx, ny]) => {
        if ((frame + nx) % 60 < 20) {
          ctx.fillRect(nx - 2, ny - 2, 4, 4);
        }
      });

      // Roads lines
      ctx.strokeStyle = "rgba(255, 255, 255, 0.05)";
      ctx.lineWidth = 14;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";

      ctx.beginPath(); ctx.moveTo(160, 10); ctx.lineTo(160, 210); ctx.stroke(); // NH-8
      ctx.beginPath(); ctx.moveTo(10, 110); ctx.lineTo(310, 110); ctx.stroke(); // Station
      ctx.beginPath(); ctx.moveTo(20, 30); ctx.lineTo(160, 110); ctx.stroke(); // Sector
      
      ctx.strokeStyle = "rgba(255, 255, 255, 0.03)";
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.arc(160, 110, 75, 0, Math.PI * 2);
      ctx.stroke();

      // Congestion levels
      const highColor = "rgba(239, 68, 68, 0.9)";
      const medColor = "rgba(234, 179, 8, 0.8)";
      const lowColor = "rgba(16, 185, 129, 0.7)";

      ctx.lineWidth = 4;
      
      ctx.beginPath();
      ctx.moveTo(160, 10); ctx.lineTo(160, 110);
      ctx.strokeStyle = level === "High" ? highColor : level === "Medium" ? medColor : lowColor;
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(160, 110); ctx.lineTo(160, 210);
      ctx.strokeStyle = level === "High" ? medColor : lowColor;
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(10, 110); ctx.lineTo(160, 110);
      ctx.strokeStyle = level === "High" ? highColor : medColor;
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(160, 110); ctx.lineTo(310, 110);
      ctx.strokeStyle = lowColor;
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(20, 30); ctx.lineTo(160, 110);
      ctx.strokeStyle = lowColor;
      ctx.stroke();

      // Radar scan pulse sweep
      const radarPulse = (frame % 80) * 1.2;
      ctx.strokeStyle = `rgba(14, 165, 233, ${Math.max(0, 1 - radarPulse / 95) * 0.15})`;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(160, 110, radarPulse, 0, Math.PI * 2);
      ctx.stroke();

      // Move and draw particles
      particles.forEach(p => {
        p.update();
        p.draw();
      });

      // Labels
      ctx.font = "bold 9px Outfit, sans-serif";
      ctx.fillStyle = "rgba(255, 255, 255, 0.4)";
      ctx.fillText("NH-8 BYPASS", 175, 30);
      ctx.fillText("STATION RD", 18, 128);
      ctx.fillText("SECTOR LINK", 40, 50);

      // Pulsing waves from central junction A
      const waveRadius = (frame % 60) * 0.7;
      ctx.strokeStyle = `rgba(239, 68, 68, ${Math.max(0, 1 - waveRadius / 40) * 0.6})`;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(160, 110, waveRadius, 0, Math.PI * 2);
      ctx.stroke();

      // Junction core
      ctx.fillStyle = "#ef4444";
      ctx.beginPath();
      ctx.arc(160, 110, 6, 0, Math.PI * 2);
      ctx.shadowColor = "#ef4444";
      ctx.shadowBlur = 10;
      ctx.fill();
      ctx.shadowBlur = 0;

      // Sector 4 peak zone
      const orangePulse = 30 + Math.sin(frame * 0.08) * 8;
      const grad = ctx.createRadialGradient(65, 65, 2, 65, 65, orangePulse);
      grad.addColorStop(0, "rgba(249, 115, 22, 0.55)");
      grad.addColorStop(0.5, "rgba(249, 115, 22, 0.18)");
      grad.addColorStop(1, "rgba(249, 115, 22, 0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(65, 65, orangePulse, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "rgba(249, 115, 22, 1)";
      ctx.beginPath();
      ctx.arc(65, 65, 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "rgba(255, 255, 255, 0.7)";
      ctx.fillText("PEAK TRAFFIC", 40, 84);
      ctx.fillStyle = "#ef4444";
      ctx.fillText("ACCIDENT ZONE JUNCTION A", 94, 98);

      animationId = requestAnimationFrame(draw);
    };

    draw();

    return () => {
      cancelAnimationFrame(animationId);
    };
  }, [level]);

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "0.5rem" }}>
      <canvas 
        ref={canvasRef} 
        width={320} 
        height={220} 
        style={{ 
          borderRadius: "0.75rem", 
          border: "1px solid rgba(14, 165, 233, 0.2)", 
          background: "#030712",
          boxShadow: "0 0 20px rgba(14, 165, 233, 0.1) inset" 
        }}
      />
      <div style={{ display: "flex", justifyContent: "space-between", width: "100%", fontSize: "0.8rem", color: "hsl(var(--text-muted))", padding: "0 0.5rem" }}>
        <span style={{ display: "flex", alignItems: "center", gap: "0.25rem" }}>
          <span style={{ width: "8px", height: "8px", borderRadius: "50%", background: "#ef4444", display: "inline-block" }}></span>
          Congested / Hazard
        </span>
        <span style={{ display: "flex", alignItems: "center", gap: "0.25rem" }}>
          <span style={{ width: "8px", height: "8px", borderRadius: "50%", background: "#eab308", display: "inline-block" }}></span>
          Medium Delay
        </span>
        <span style={{ display: "flex", alignItems: "center", gap: "0.25rem" }}>
          <span style={{ width: "8px", height: "8px", borderRadius: "50%", background: "#10b981", display: "inline-block" }}></span>
          Clear Flow
        </span>
      </div>
    </div>
  );
}

// A simple React SVG Line / Area chart component for trends
function DashboardTrendChart({ data }) {
  if (!data || data.length === 0) {
    return (
      <div className="empty-chart-msg" style={{ display: "flex", alignItems: "center", justifyContent: "center", width: "100%", height: "140px", color: "hsl(var(--text-muted))", fontSize: "0.85rem", border: "1px dashed hsl(var(--border-color))", borderRadius: "0.5rem", background: "rgba(0,0,0,0.1)" }}>
        No violation trends recorded in this date range.
      </div>
    );
  }

  const maxCount = Math.max(...data.map(d => d.count), 5);
  const width = 500;
  const height = 180;
  const paddingLeft = 35;
  const paddingRight = 15;
  const paddingTop = 15;
  const paddingBottom = 25;

  const graphWidth = width - paddingLeft - paddingRight;
  const graphHeight = height - paddingTop - paddingBottom;

  const points = data.map((d, index) => {
    const x = paddingLeft + (index / Math.max(1, data.length - 1)) * graphWidth;
    const y = paddingTop + graphHeight - (d.count / maxCount) * graphHeight;
    return { x, y, date: d.date, count: d.count };
  });

  const linePath = points.map((p, index) => `${index === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ');
  const areaPath = points.length > 0 
    ? `${linePath} L ${points[points.length - 1].x} ${paddingTop + graphHeight} L ${points[0].x} ${paddingTop + graphHeight} Z`
    : '';

  return (
    <div style={{ width: "100%" }}>
      <svg viewBox={`0 0 ${width} ${height}`} width="100%" height={height} style={{ overflow: "visible" }}>
        <defs>
          <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="hsla(199, 89%, 48%, 0.35)" />
            <stop offset="100%" stopColor="hsla(199, 89%, 48%, 0)" />
          </linearGradient>
        </defs>
        
        {[0, 0.25, 0.5, 0.75, 1].map((ratio, idx) => {
          const y = paddingTop + graphHeight * ratio;
          const labelVal = Math.round(maxCount * (1 - ratio));
          return (
            <g key={idx} opacity={0.15}>
              <line x1={paddingLeft} y1={y} x2={width - paddingRight} y2={y} stroke="hsl(var(--text-primary))" strokeWidth={1} strokeDasharray="3 3" />
              <text x={paddingLeft - 8} y={y + 3} textAnchor="end" fill="hsl(var(--text-primary))" style={{ fontSize: '9px', fontFamily: 'monospace' }}>
                {labelVal}
              </text>
            </g>
          );
        })}

        {data.length > 1 && [0, Math.floor(data.length / 2), data.length - 1].map((dataIdx, idx) => {
          if (dataIdx >= data.length) return null;
          const p = points[dataIdx];
          const rawDate = new Date(p.date);
          const dateStr = rawDate.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
          return (
            <text key={idx} x={p.x} y={paddingTop + graphHeight + 15} textAnchor="middle" fill="hsl(var(--text-muted))" style={{ fontSize: '9px' }}>
              {dateStr}
            </text>
          );
        })}

        {areaPath && <path d={areaPath} fill="url(#areaGrad)" />}
        {linePath && <path d={linePath} fill="none" stroke="hsl(var(--accent-cyan))" strokeWidth={2.5} />}

        {points.map((p, idx) => (
          <g key={idx} className="chart-dot-group">
            <circle cx={p.x} cy={p.y} r={3.5} fill="hsl(var(--accent-cyan))" stroke="hsl(var(--bg-main))" strokeWidth={1} />
            <title>{`${p.date}: ${p.count} violations`}</title>
          </g>
        ))}
      </svg>
    </div>
  );
}

// A simple React hour-of-day heatmap component
function ViolationHeatmap({ data }) {
  if (!data || data.length === 0) {
    return <div style={{ color: "hsl(var(--text-muted))", fontSize: "0.85rem", textAlign: "center", padding: "1.5rem" }}>No heatmap data.</div>;
  }

  const maxCount = Math.max(...data.map(d => d.count), 1);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", width: "100%" }}>
      <div className="heatmap-grid">
        {data.map((d) => {
          const intensity = d.count / maxCount;
          const displayHour = d.hour === 0 ? "12 AM" : d.hour === 12 ? "12 PM" : d.hour > 12 ? `${d.hour - 12} PM` : `${d.hour} AM`;
          return (
            <div 
              key={d.hour} 
              className="heatmap-block"
              style={{
                backgroundColor: d.count > 0 ? `rgba(239, 68, 68, ${0.15 + intensity * 0.85})` : "rgba(255, 255, 255, 0.02)",
                border: d.count > 0 ? "1px solid rgba(239, 68, 68, 0.4)" : "1px solid hsl(var(--border-color))",
              }}
              title={`${displayHour}: ${d.count} violations`}
            >
              <span className="heatmap-tooltip">{displayHour}: {d.count} Cases</span>
            </div>
          );
        })}
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem", color: "hsl(var(--text-muted))" }}>
        <span>12 AM (Left)</span>
        <span>12 PM (Middle)</span>
        <span>11 PM (Right)</span>
      </div>
    </div>
  );
}

export default function App() {
  const [dragActive, setDragActive] = useState(false);
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [status, setStatus] = useState("upload"); // upload, preview, loading, results, error
  const [result, setResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");
  const [hoveredIndex, setHoveredIndex] = useState(null);
  const [hoveredClass, setHoveredClass] = useState(null);
  const [evidenceTab, setEvidenceTab] = useState("table"); // table, json
  const [copied, setCopied] = useState(false);
  
  const [currentView, setCurrentView] = useState("analyze"); // analyze, dashboard
  const [dateFilter, setDateFilter] = useState("all"); // all, today, last-7, last-30, custom
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [expandedRowId, setExpandedRowId] = useState(null);

  // e-Challan preview states
  const [selectedChallan, setSelectedChallan] = useState(null);

  const handleOpenChallan = (ev) => {
    setSelectedChallan(ev);
  };

  const handleCloseChallan = () => {
    setSelectedChallan(null);
  };

  const getFineAmount = (violationType) => {
    switch (violationType) {
      case "No Helmet": return { code: "SEC-129-MVA", amount: 500 };
      case "Triple Riding": return { code: "SEC-128-MVA", amount: 1000 };
      case "Wrong Side": return { code: "SEC-184-MVA", amount: 1500 };
      case "Signal Jump": return { code: "SEC-119-MVA", amount: 1000 };
      default: return { code: "SEC-177-MVA", amount: 500 };
    }
  };

  const getMockLocation = (evidenceId) => {
    if (!evidenceId) return "Highway Corridor 4";
    const zones = [
      "Junction A - NH-8 Corridor",
      "Junction B - Station Road Intersection",
      "Sector Link Highway Bypass",
      "Outer Ring Bypass Corridor"
    ];
    let hash = 0;
    for (let i = 0; i < evidenceId.length; i++) {
      hash = evidenceId.charCodeAt(i) + ((hash << 5) - hash);
    }
    return zones[Math.abs(hash) % zones.length];
  };

  // Calibration states for wrong side and signal jump detection
  const [stopLineRatio, setStopLineRatio] = useState(0.55);
  const [laneBoundaryRatio, setLaneBoundaryRatio] = useState(0.58);

  const handleResetCalibration = () => {
    setStopLineRatio(0.55);
    setLaneBoundaryRatio(0.58);
  };
  
  // Track image dimensions for bounding box scaling
  const imgRef = useRef(null);
  const [imgDims, setImgDims] = useState({ width: 0, height: 0, left: 0, top: 0 });

  const updateImgDims = () => {
    if (imgRef.current) {
      setImgDims({
        width: imgRef.current.clientWidth,
        height: imgRef.current.clientHeight,
        left: imgRef.current.offsetLeft,
        top: imgRef.current.offsetTop
      });
    }
  };

  useEffect(() => {
    if (!imgRef.current) return;
    
    const observer = new ResizeObserver(() => {
      updateImgDims();
    });
    
    observer.observe(imgRef.current);
    updateImgDims();
    
    return () => {
      observer.disconnect();
    };
  }, [previewUrl, result]);
  
  const [dashboardStats, setDashboardStats] = useState({
    total: 0,
    helmet: 0,
    triple_riding: 0,
    wrong_side: 0,
    signal_jump: 0
  });
  const [congestionStats, setCongestionStats] = useState({
    avg_congestion: 0,
    max_congestion: 0,
    avg_vehicles: 0
  });
  const [trendsData, setTrendsData] = useState([]);
  const [heatmapData, setHeatmapData] = useState([]);
  const [dashboardRecords, setDashboardRecords] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [dashboardLoading, setDashboardLoading] = useState(false);

  const fetchDashboardData = async (query = "", start = "", end = "") => {
    setDashboardLoading(true);
    try {
      const params = [];
      if (query) params.push(`q=${encodeURIComponent(query)}`);
      if (start) params.push(`start_date=${encodeURIComponent(start)}`);
      if (end) params.push(`end_date=${encodeURIComponent(end)}`);
      
      const queryString = params.length > 0 ? `?${params.join("&")}` : "";
      const response = await fetch(`/api/dashboard${queryString}`);
      if (!response.ok) throw new Error("Failed to fetch dashboard data");
      const data = await response.json();
      
      setDashboardStats(data.stats);
      setDashboardRecords(data.records);
      setCongestionStats(data.congestion || { avg_congestion: 0, max_congestion: 0, avg_vehicles: 0 });
      setTrendsData(data.trends || []);
      setHeatmapData(data.heatmap || []);
    } catch (err) {
      console.error("Dashboard fetch error:", err);
    } finally {
      setDashboardLoading(false);
    }
  };

  useEffect(() => {
    if (currentView === "dashboard") {
      let start = "";
      let end = "";
      const todayStr = new Date().toISOString().split('T')[0];
      
      if (dateFilter === "today") {
        start = todayStr;
        end = todayStr;
      } else if (dateFilter === "last-7") {
        const d = new Date();
        d.setDate(d.getDate() - 7);
        start = d.toISOString().split('T')[0];
        end = todayStr;
      } else if (dateFilter === "last-30") {
        const d = new Date();
        d.setDate(d.getDate() - 30);
        start = d.toISOString().split('T')[0];
        end = todayStr;
      } else if (dateFilter === "custom") {
        start = startDate;
        end = endDate;
      }
      
      fetchDashboardData(searchQuery, start, end);
    }
  }, [currentView, searchQuery, dateFilter, startDate, endDate]);

  const fileInputRef = useRef(null);

  // Drag and drop handlers
  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      validateAndSetFile(droppedFile);
    }
  };

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      validateAndSetFile(selectedFile);
    }
  };

  const validateAndSetFile = (selectedFile) => {
    if (!selectedFile.type.startsWith("image/")) {
      setErrorMsg("Please upload a valid image file (PNG, JPG, WEBP, etc.)");
      setStatus("error");
      return;
    }
    setFile(selectedFile);
    setPreviewUrl(URL.createObjectURL(selectedFile));
    setStatus("preview");
    setErrorMsg("");
  };

  const handleTriggerUpload = () => {
    fileInputRef.current.click();
  };

  const handleCancelPreview = () => {
    setFile(null);
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    setStatus("upload");
    setResult(null);
    setHoveredIndex(null);
    setHoveredClass(null);
    setEvidenceTab("table");
    setCopied(false);
  };

  const handleAnalyze = async () => {
    if (!file) return;

    setStatus("loading");
    const formData = new FormData();
    formData.append("file", file);
    formData.append("stop_line_ratio", stopLineRatio);
    formData.append("lane_boundary_ratio", laneBoundaryRatio);

    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Failed to analyze image");
      }

      const data = await response.json();
      setResult(data);
      setStatus("results");
    } catch (err) {
      console.error(err);
      setErrorMsg(err.message || "An error occurred during analysis.");
      setStatus("error");
    }
  };

  const handleCopyEvidenceJson = () => {
    if (!result || !result.evidence_report) return;
    const jsonStr = JSON.stringify(result.evidence_report, null, 2);
    navigator.clipboard.writeText(jsonStr).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  };

  // Get corresponding vehicle icon
  const getVehicleIcon = (vClass, size = 20) => {
    switch (vClass) {
      case "Car": return <Car size={size} />;
      case "Bike": return <Bike size={size} />;
      case "Truck": return <Truck size={size} />;
      case "Bus": return <Bus size={size} />;
      case "Auto-rickshaw": return <RickshawIcon size={size} />;
      default: return <Car size={size} />;
    }
  };

  const formatIsoTimestamp = (isoStr) => {
    if (!isoStr) return "";
    try {
      const d = new Date(isoStr);
      return d.toLocaleString();
    } catch (e) {
      return isoStr;
    }
  };

  return (
    <div className="app-container">
      {/* Main Content Area */}
      <main className="main-content">
        {/* Header */}
        <header className="app-header">
          <div className="logo-container">
            <Cpu className="logo-icon" />
            <h1 className="app-title">SmartVision AI</h1>
          </div>
          <p className="app-subtitle">
            Autonomous SQLite Evidence Generation & Neural OCR Multi-Vehicle Corridor Analytics.
          </p>
        </header>

        {/* Tab Navigation */}
        <div className="app-navigation-bar">
          <button 
            className={`nav-tab ${currentView === 'analyze' ? 'active' : ''}`}
            onClick={() => setCurrentView('analyze')}
          >
            <Cpu size={18} />
            <span>Analyze Image</span>
          </button>
          <button 
            className={`nav-tab ${currentView === 'dashboard' ? 'active' : ''}`}
            onClick={() => setCurrentView('dashboard')}
          >
            <Database size={18} />
            <span>SQLite Evidence Dashboard</span>
          </button>
        </div>

        {currentView === "analyze" && (
          <>
        {status === "upload" && (
          <div className="upload-wrapper">
            <div 
              className={`dropzone glass-card ${dragActive ? "drag-active" : ""}`}
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
              onClick={handleTriggerUpload}
            >
              <div className="dropzone-glow"></div>
              <input 
                type="file" 
                ref={fileInputRef} 
                className="file-input" 
                onChange={handleFileSelect} 
                accept="image/*"
              />
              <div className="upload-icon-container">
                <UploadCloud size={40} />
              </div>
              <h2 className="upload-title">Drag & drop your image here</h2>
              <p className="upload-subtitle">Supports JPG, PNG, WEBP up to 10MB</p>
              <button type="button" className="btn btn-primary">
                Browse Files
              </button>
            </div>
          </div>
        )}

        {/* State: Error */}
        {status === "error" && (
          <div className="upload-wrapper" style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <div className="glass-card" style={{ padding: "2.5rem", textAlign: "center", display: "flex", flexDirection: "column", alignItems: "center", gap: "1rem" }}>
              <AlertCircle size={48} style={{ color: "hsl(var(--color-danger))" }} />
              <h3 style={{ fontSize: "1.3rem" }}>Analysis Failed</h3>
              <p style={{ color: "hsl(var(--text-secondary))", maxWidth: "450px" }}>{errorMsg}</p>
              <button className="btn btn-primary" onClick={handleCancelPreview} style={{ marginTop: "1rem" }}>
                Try Again
              </button>
            </div>
          </div>
        )}

        {/* State: Preview */}
        {status === "preview" && (
          <div className="upload-wrapper">
            <div className="glass-card preview-container">
              <h3 style={{ fontSize: "1.25rem", borderBottom: "1px solid hsl(var(--border-color))", paddingBottom: "0.5rem" }}>
                Image Preview
              </h3>
              
              <div className="image-preview-wrapper">
                <img src={previewUrl} alt="Uploaded preview" className="preview-image" />
              </div>

              <div className="preview-meta">
                <span><strong>Name:</strong> {file.name}</span>
                <span><strong>Size:</strong> {(file.size / 1024).toFixed(1)} KB</span>
              </div>

              {/* Calibration Controls */}
              <div className="calibration-settings glass-card" style={{ padding: "1.25rem", border: "1px solid rgba(255, 255, 255, 0.05)", background: "rgba(2, 6, 23, 0.35)", borderRadius: "0.75rem", display: "flex", flexDirection: "column", gap: "1rem" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <h4 style={{ fontSize: "0.95rem", color: "hsl(var(--accent-cyan))", display: "flex", alignItems: "center", gap: "0.35rem", margin: 0 }}>
                    <Sliders size={16} />
                    Detection Calibration Settings
                  </h4>
                  <button 
                    type="button" 
                    className="btn btn-secondary" 
                    onClick={handleResetCalibration}
                    style={{ padding: "0.25rem 0.6rem", fontSize: "0.75rem", borderRadius: "0.375rem" }}
                  >
                    Reset to Default
                  </button>
                </div>
                
                <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: "0.75rem", fontSize: "0.85rem" }}>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span style={{ color: "hsl(var(--text-secondary))" }}>Stop Line Position (Signal Jump)</span>
                      <span style={{ fontFamily: "monospace", color: "hsl(var(--accent-cyan))" }}>{(stopLineRatio * 100).toFixed(0)}% height</span>
                    </div>
                    <input 
                      type="range" 
                      min="0.30" 
                      max="0.80" 
                      step="0.01" 
                      value={stopLineRatio} 
                      onChange={(e) => setStopLineRatio(parseFloat(e.target.value))}
                      style={{ width: "100%", accentColor: "hsl(var(--accent-cyan))", cursor: "pointer" }}
                    />
                  </div>
                  
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span style={{ color: "hsl(var(--text-secondary))" }}>Lane Boundary (Wrong Side)</span>
                      <span style={{ fontFamily: "monospace", color: "hsl(var(--accent-cyan))" }}>{(laneBoundaryRatio * 100).toFixed(0)}% width</span>
                    </div>
                    <input 
                      type="range" 
                      min="0.30" 
                      max="0.80" 
                      step="0.01" 
                      value={laneBoundaryRatio} 
                      onChange={(e) => setLaneBoundaryRatio(parseFloat(e.target.value))}
                      style={{ width: "100%", accentColor: "hsl(var(--accent-cyan))", cursor: "pointer" }}
                    />
                  </div>
                  
                  {/* Shoulder Margin (Illegal Parking) slider is removed */}
                </div>
              </div>

              <div className="preview-actions">
                <button className="btn btn-secondary" onClick={handleCancelPreview}>
                  Cancel
                </button>
                <button className="btn btn-primary" onClick={handleAnalyze}>
                  <Activity size={18} />
                  Analyze Image
                </button>
              </div>
            </div>
          </div>
        )}

        {/* State: Loading / Scanning */}
        {status === "loading" && (
          <div className="upload-wrapper">
            <div className="glass-card preview-container" style={{ position: "relative" }}>
              <h3 style={{ fontSize: "1.25rem", borderBottom: "1px solid hsl(var(--border-color))", paddingBottom: "0.5rem" }}>
                Analyzing Violations & Recording Evidence...
              </h3>
              
              <div className="image-preview-wrapper">
                <img src={previewUrl} alt="Scanning preview" className="preview-image" style={{ opacity: 0.6 }} />
                <div className="scanner-overlay">
                  <div className="scanner-beam"></div>
                </div>
                <div className="loading-text">
                  <div className="pulse-dot"></div>
                  <span>GENERATING SQL EVIDENCE CHAINS...</span>
                </div>
              </div>

              <div className="preview-meta">
                <span><strong>File:</strong> {file.name}</span>
                <span>Running enhanced plate filters & creating SQLite records...</span>
              </div>
            </div>
          </div>
        )}

        {/* State: Results */}
        {status === "results" && result && (
          <div className="results-container">
            
            {/* Visual Column: Side-by-Side Images */}
            <div className="glass-card results-image-card" style={{ gridColumn: "1 / -1" }}>
              <h3 className="results-title">
                <ImageIcon size={20} style={{ color: "hsl(var(--accent-cyan))" }} />
                Analysis Results (Original Image vs. Annotated YOLO + OCR Output)
              </h3>

              <div className="side-by-side-layout">
                {/* Original Image Panel */}
                <div className="image-panel-container">
                  <h4 className="panel-title">Original Image</h4>
                  <div className="image-preview-wrapper">
                    <div className="overlay-container" style={{ position: "relative", width: "100%", height: "100%", display: "flex", justifyContent: "center", alignItems: "center" }}>
                      <img 
                        ref={imgRef}
                        src={previewUrl} 
                        alt="Original scene" 
                        className="preview-image" 
                        style={{ borderRadius: "0.5rem" }} 
                        onLoad={updateImgDims}
                      />
                      
                      {/* Bounding box hover overlays wrapper (aligned exactly to measured img dimensions) */}
                      <div style={{
                        position: "absolute",
                        left: `${imgDims.left}px`,
                        top: `${imgDims.top}px`,
                        width: `${imgDims.width}px`,
                        height: `${imgDims.height}px`,
                        pointerEvents: "none"
                      }}>
                        {result.detections.map((det, index) => {
                          const [xMin, yMin, xMax, yMax] = det.box;
                          const isHovered = hoveredIndex === index || (det.violation && hoveredClass === det.violation);
                          const boxColor = det.violation 
                            ? "#ff4444" 
                            : det.label === "Car" 
                              ? "#00f0ff" 
                              : det.label === "Bike" 
                                ? "#c832ff" 
                                : det.label === "Truck" 
                                  ? "#3264ff" 
                                  : det.label === "Bus" 
                                    ? "#ff7800" 
                                    : det.label === "Auto-rickshaw" 
                                      ? "#ffc800" 
                                      : det.label === "Number Plate" 
                                        ? "#ffd700" 
                                        : "#00f0ff";
                          
                          return (
                            <div
                              key={index}
                              className="detection-box"
                              style={{
                                position: "absolute",
                                left: `${xMin * 100}%`,
                                top: `${yMin * 100}%`,
                                width: `${(xMax - xMin) * 100}%`,
                                height: `${(yMax - yMin) * 100}%`,
                                borderColor: boxColor,
                                boxShadow: isHovered ? `0 0 14px ${boxColor}` : 'none',
                                backgroundColor: isHovered ? 'rgba(255, 255, 255, 0.08)' : 'transparent',
                                zIndex: isHovered ? 5 : 2,
                                pointerEvents: "auto"
                              }}
                              onMouseEnter={() => setHoveredIndex(index)}
                              onMouseLeave={() => setHoveredIndex(null)}
                            >
                              <span className="detection-label" style={{ background: boxColor, color: boxColor === "#ffc800" || boxColor === "#ffd700" ? "#000" : "#fff" }}>
                                {det.violation ? `ALERT: ${det.violation}` : det.label}
                              </span>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Annotated Image Panel */}
                <div className="image-panel-container">
                  <h4 className="panel-title">Annotated Image (YOLO + EasyOCR Plate Detections)</h4>
                  <div className="image-preview-wrapper">
                    <img 
                      src={result.annotated_image} 
                      alt="Annotated scene" 
                      className="preview-image" 
                      style={{ borderRadius: "0.5rem" }} 
                    />
                  </div>
                </div>
              </div>

              <div className="preview-meta">
                <span>Violations highlighted in <strong>RED</strong>. License plates highlighted in <strong>GOLD</strong>. General confidence percentages hidden.</span>
              </div>
            </div>

            {/* Evidence Generation Card (SQLite DB logs & JSON reports) */}
            <div className="glass-card results-data-card" style={{ gridColumn: "1 / -1" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "1px solid hsl(var(--border-color))", paddingBottom: "0.75rem", flexWrap: "wrap", gap: "1rem" }}>
                <h3 className="results-title" style={{ borderBottom: "none", paddingBottom: 0 }}>
                  <Database size={20} style={{ color: "hsl(var(--color-danger))" }} />
                  Automated Evidence Generation (SQLite Archive)
                </h3>
                
                {/* Tabs & Copy controls */}
                <div style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
                  <div className="tab-control-group">
                    <button 
                      className={`tab-btn ${evidenceTab === 'table' ? 'active' : ''}`}
                      onClick={() => setEvidenceTab("table")}
                    >
                      Evidence Logs
                    </button>
                    <button 
                      className={`tab-btn ${evidenceTab === 'json' ? 'active' : ''}`}
                      onClick={() => setEvidenceTab("json")}
                    >
                      JSON Report
                    </button>
                  </div>
                  {result.evidence_report && result.evidence_report.length > 0 && (
                    <button 
                      className="btn btn-secondary btn-icon" 
                      onClick={handleCopyEvidenceJson}
                      title="Copy JSON to Clipboard"
                      style={{ padding: "0.5rem 0.75rem", fontSize: "0.85rem" }}
                    >
                      {copied ? <Check size={16} style={{ color: "hsl(var(--color-success))" }} /> : <Copy size={16} />}
                      {copied ? "Copied!" : "Copy JSON"}
                    </button>
                  )}
                </div>
              </div>

              {evidenceTab === "table" ? (
                <div style={{ overflowX: "auto" }}>
                  <table className="evidence-table">
                    <thead>
                      <tr>
                        <th>Evidence ID</th>
                        <th>Violation Type</th>
                        <th>Vehicle Number</th>
                        <th style={{ textAlign: "right" }}>Timestamp</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.evidence_report && result.evidence_report.map((ev) => (
                        <tr key={ev.evidence_id} className="evidence-row clickable-row" onClick={() => handleOpenChallan(ev)} style={{ cursor: "pointer" }}>
                          <td className="evidence-id-cell">{ev.evidence_id}</td>
                          <td>
                            <span className="violation-pill alert" style={{ borderRadius: "4px" }}>
                              {ev.violation_type}
                            </span>
                          </td>
                          <td className="evidence-plate-cell">
                            <div>{ev.vehicle_number}</div>
                            {ev.confidence !== undefined && (
                              <div style={{ fontSize: "0.75rem", color: "hsl(var(--text-muted))", marginTop: "0.15rem" }}>
                                Confidence: {Math.round(ev.confidence * 100)}%
                              </div>
                            )}
                          </td>
                          <td style={{ display: "flex", justifyContent: "flex-end", alignItems: "center", gap: "1rem" }}>
                            <span style={{ color: "hsl(var(--text-muted))", fontSize: "0.85rem" }}>
                              {formatIsoTimestamp(ev.timestamp)}
                            </span>
                            <button 
                              type="button" 
                              className="btn btn-secondary" 
                              style={{ padding: "0.2rem 0.5rem", fontSize: "0.75rem", borderRadius: "0.25rem" }}
                              onClick={(e) => {
                                e.stopPropagation();
                                handleOpenChallan(ev);
                              }}
                            >
                              e-Challan
                            </button>
                          </td>
                        </tr>
                      ))}
                      {(!result.evidence_report || result.evidence_report.length === 0) && (
                        <tr>
                          <td colSpan={4} style={{ textAlign: "center", padding: "2rem", color: "hsl(var(--text-muted))" }}>
                            No safety violations detected. No SQLite evidence entries logged.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="json-report-viewer">
                  <pre>
                    {result.evidence_report && result.evidence_report.length > 0
                      ? JSON.stringify(result.evidence_report, null, 2)
                      : "[\n  // No safety violations logged\n]"}
                  </pre>
                </div>
              )}
            </div>

            {/* EasyOCR Number Plate Card */}
            <div className="glass-card results-data-card" style={{ gridColumn: "1 / -1" }}>
              <h3 className="results-title">
                <Fingerprint size={20} style={{ color: "rgb(255, 215, 0)" }} />
                License Plate OCR Extraction Pipeline (Enhanced Accuracy)
              </h3>
              {result.license_plate ? (
                <div className="ocr-dashboard" style={{ gridTemplateColumns: "1fr" }}>
                  <div className="ocr-plate-container" style={{ width: "100%", maxWidth: "450px", margin: "0 auto", display: "flex", flexDirection: "column", alignItems: "center" }}>
                    <span className="ocr-sub">Extracted Vehicle Number</span>
                    <span className="ocr-plate-text">Plate: {result.license_plate.plate_text}</span>
                    {result.license_plate.confidence !== undefined && (
                      <span className="ocr-confidence" style={{ fontSize: "1.1rem", fontWeight: "600", color: "hsl(var(--text-secondary))", marginTop: "0.25rem" }}>
                        Confidence: {Math.round(result.license_plate.confidence * 100)}%
                      </span>
                    )}
                    <span className="ocr-indicator-desc" style={{ marginTop: "1rem", textAlign: "center" }}>
                      Status: Alphanumeric signature verified. OpenCV grayscale scaling, bilateral filtering, and Otsu thresholds applied.
                    </span>
                  </div>
                </div>
              ) : (
                <div style={{ padding: "1.5rem", textAlign: "center", color: "hsl(var(--text-muted))" }}>
                  No vehicle license plate detected in focal regions.
                </div>
              )}
            </div>

            {/* Violations Dashboard Section */}
            <div className="glass-card results-data-card" style={{ gridColumn: "span 1" }}>
              <h3 className="results-title">
                <ShieldAlert size={20} style={{ color: "hsl(var(--color-danger))" }} />
                Violations Dashboard
              </h3>

              <table className="violations-table">
                <thead>
                  <tr>
                    <th>Violation Category</th>
                    <th style={{ textAlign: "center" }}>Count</th>
                    <th style={{ textAlign: "center" }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(result.violations).map(([violation, count]) => {
                    const isAlert = count > 0;
                    return (
                      <tr 
                        key={violation}
                        className={isAlert ? "violation-row-alert" : ""}
                        onMouseEnter={() => setHoveredClass(violation)}
                        onMouseLeave={() => setHoveredClass(null)}
                        style={{ cursor: "pointer" }}
                      >
                        <td className="violation-name-cell">
                          <span className={`status-dot ${isAlert ? "alert" : "clear"}`}></span>
                          {violation}
                        </td>
                        <td className="violation-count-cell" style={{ fontWeight: isAlert ? "800" : "500" }}>
                          {count}
                        </td>
                        <td style={{ textAlign: "center" }}>
                          <span className={`violation-pill ${isAlert ? "alert" : "clear"}`}>
                            {isAlert ? "ALERT" : "COMPLIANT"}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              
              <div className="summary-panel" style={{ fontSize: "0.85rem", padding: "0.75rem 1rem", marginTop: "auto" }}>
                {result.description}
              </div>
            </div>

            {/* Traffic Density & Congestion Predictor Widget */}
            <div className="glass-card results-data-card" style={{ gridColumn: "span 1" }}>
              <h3 className="results-title">
                <TrendingUp size={20} style={{ color: "hsl(var(--accent-cyan))" }} />
                Congestion Predictor (Next 15m)
              </h3>
              
              <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem", justifyContent: "center", height: "100%" }}>
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.5rem", fontSize: "0.9rem" }}>
                    <span style={{ color: "hsl(var(--text-secondary))" }}>Estimated Congestion Rate</span>
                    <span style={{ fontWeight: "800", color: result.traffic_density.level === "High" ? "hsl(var(--color-danger))" : result.traffic_density.level === "Medium" ? "hsl(var(--color-warning))" : "hsl(var(--color-success))" }}>
                      {result.congestion_prediction.percentage}% ({result.congestion_prediction.level})
                    </span>
                  </div>
                  <div className="congestion-progress-bg">
                    <div 
                      className={`congestion-progress-bar ${result.congestion_prediction.level.toLowerCase()}`}
                      style={{ width: `${result.congestion_prediction.percentage}%` }}
                    />
                  </div>
                </div>

                <div className="metadata-grid" style={{ gridTemplateColumns: "1fr 1fr" }}>
                  <div className="metadata-box">
                    <span className="metadata-label">Active Density</span>
                    <span className="metadata-value" style={{ color: result.traffic_density.level === "High" ? "hsl(var(--color-danger))" : "inherit" }}>
                      {result.traffic_density.level}
                    </span>
                  </div>
                  <div className="metadata-box">
                    <span className="metadata-label">Prediction Status</span>
                    <span className="metadata-value" style={{ display: "flex", alignItems: "center", gap: "0.25rem", fontSize: "0.95rem" }}>
                      <Clock size={16} />
                      Forecast Set
                    </span>
                  </div>
                </div>

                <p style={{ fontSize: "0.85rem", color: "hsl(var(--text-secondary))", lineHeight: "1.5" }}>
                  <strong>Prediction Summary:</strong> {result.congestion_prediction.description}
                </p>
              </div>
            </div>

            {/* Upgraded Canvas Traffic Heatmap Card */}
            <div className="glass-card results-data-card" style={{ gridColumn: "span 1" }}>
              <h3 className="results-title">
                <MapPin size={20} style={{ color: "hsl(var(--accent-cyan))" }} />
                Smart City Traffic Heatmap
              </h3>
              <div style={{ display: "flex", justifyContent: "center", padding: "0.5rem 0" }}>
                <TrafficHeatmap level={result.traffic_density.level} />
              </div>
            </div>

            {/* AI Mobility Recommendations Card */}
            <div className="glass-card results-data-card" style={{ gridColumn: "span 1" }}>
              <h3 className="results-title">
                <Zap size={20} style={{ color: "hsl(var(--accent-amber))" }} />
                AI Generated Recommendations
              </h3>

              <div style={{ display: "flex", flexDirection: "column", gap: "1rem", overflowY: "auto", maxHeight: "230px", paddingRight: "0.25rem" }}>
                {result.recommendations.map((rec) => (
                  <div key={rec.id} className="recommendation-bubble">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.25rem" }}>
                      <span className="rec-title">{rec.title}</span>
                      <span className={`rec-badge ${rec.ratio === 'Alert' ? 'alert' : rec.ratio === 'Optimal' ? 'optimal' : ''}`}>{rec.ratio}</span>
                    </div>
                    <p className="rec-action">{rec.action}</p>
                    <p className="rec-details">{rec.details}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* General Specs Dashboard Grid */}
            <div className="glass-card results-data-card" style={{ gridColumn: "1 / -1" }}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: "2rem" }}>
                
                {/* Counts List */}
                <div className="counts-grid" style={{ gridTemplateColumns: "repeat(5, 1fr)" }}>
                  {Object.entries(result.counts).map(([vClass, count]) => {
                    const borderColors = {
                      "Car": "199 89% 48%",
                      "Bike": "263 70% 50%",
                      "Truck": "224 80% 55%",
                      "Bus": "38 92% 50%",
                      "Auto-rickshaw": "45 95% 50%"
                    };
                    const colorVar = borderColors[vClass] || "224 20% 18%";
                    return (
                      <div 
                        key={vClass}
                        className="count-badge-card"
                        style={{
                          borderColor: `hsla(${colorVar}, 0.2)`
                        }}
                      >
                        <div className="count-icon" style={{ color: `hsl(${colorVar})` }}>
                          {getVehicleIcon(vClass, 24)}
                        </div>
                        <div className="count-stats">
                          <span className="count-label">{vClass}s</span>
                          <span className="count-number">{count}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Specifications & Resets */}
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1.5rem", flexWrap: "wrap" }}>
                  <div className="metadata-grid" style={{ flex: 1, gridTemplateColumns: "repeat(4, 1fr)" }}>
                    <div className="metadata-box" style={{ padding: "0.5rem 1rem" }}>
                      <span className="metadata-label">Format</span>
                      <span className="metadata-value" style={{ fontSize: "0.9rem" }}>{result.metadata.format}</span>
                    </div>
                    <div className="metadata-box" style={{ padding: "0.5rem 1rem" }}>
                      <span className="metadata-label">Resolution</span>
                      <span className="metadata-value" style={{ fontSize: "0.9rem" }}>{result.metadata.width} &times; {result.metadata.height}</span>
                    </div>
                    <div className="metadata-box" style={{ padding: "0.5rem 1rem" }}>
                      <span className="metadata-label">Weight</span>
                      <span className="metadata-value" style={{ fontSize: "0.9rem" }}>{result.metadata.size_kb} KB</span>
                    </div>
                    <div className="metadata-box" style={{ padding: "0.5rem 1rem" }}>
                      <span className="metadata-label">Colorspace</span>
                      <span className="metadata-value" style={{ fontSize: "0.9rem" }}>{result.metadata.mode}</span>
                    </div>
                  </div>

                  <button className="btn btn-secondary" onClick={handleCancelPreview} style={{ alignSelf: "stretch" }}>
                    <RefreshCw size={16} />
                    Analyze Another Image
                  </button>
                </div>

              </div>
            </div>

          </div>
        )}
      </>
    )}

    {currentView === "dashboard" && (
      <div className="dashboard-view-container fade-in">
        
        {/* Date Filter Card */}
        <div className="glass-card filter-card" style={{ padding: "1.25rem 1.5rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <Sliders size={18} style={{ color: "hsl(var(--accent-cyan))" }} />
              <h4 style={{ fontSize: "1.05rem", fontWeight: "600", fontFamily: "var(--font-display)" }}>Temporal Range Filters</h4>
            </div>
            
            <div className="quick-filters-group">
              <button 
                className={`filter-btn ${dateFilter === 'all' ? 'active' : ''}`}
                onClick={() => setDateFilter("all")}
              >
                All Time
              </button>
              <button 
                className={`filter-btn ${dateFilter === 'today' ? 'active' : ''}`}
                onClick={() => setDateFilter("today")}
              >
                Today
              </button>
              <button 
                className={`filter-btn ${dateFilter === 'last-7' ? 'active' : ''}`}
                onClick={() => setDateFilter("last-7")}
              >
                Last 7 Days
              </button>
              <button 
                className={`filter-btn ${dateFilter === 'last-30' ? 'active' : ''}`}
                onClick={() => setDateFilter("last-30")}
              >
                Last 30 Days
              </button>
              <button 
                className={`filter-btn ${dateFilter === 'custom' ? 'active' : ''}`}
                onClick={() => setDateFilter("custom")}
              >
                Custom Range
              </button>
            </div>
            
            {dateFilter === "custom" && (
              <div className="date-pickers-group fade-in" style={{ display: "flex", gap: "0.75rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
                  <label style={{ fontSize: "0.8rem", color: "hsl(var(--text-muted))" }}>Start:</label>
                  <input 
                    type="date" 
                    value={startDate} 
                    onChange={(e) => setStartDate(e.target.value)} 
                    className="date-input"
                  />
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
                  <label style={{ fontSize: "0.8rem", color: "hsl(var(--text-muted))" }}>End:</label>
                  <input 
                    type="date" 
                    value={endDate} 
                    onChange={(e) => setEndDate(e.target.value)} 
                    className="date-input"
                  />
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Stats Cards Grid (6 Columns) */}
        <div className="dashboard-stats-grid">
          <div className="dash-stat-card total-violations-card">
            <div className="stat-glow"></div>
            <div className="stat-header">
              <ShieldAlert className="stat-icon animate-pulse" />
              <span className="stat-title">Total Violations</span>
            </div>
            <span className="stat-number">{dashboardStats.total}</span>
            <span className="stat-desc">SQLite Logged Incidents</span>
          </div>

          <div className="dash-stat-card helmet-violations-card">
            <div className="stat-glow"></div>
            <div className="stat-header">
              <AlertCircle className="stat-icon" />
              <span className="stat-title">Helmet Compliance</span>
            </div>
            <span className="stat-number">{dashboardStats.helmet}</span>
            <span className="stat-desc">No Helmet Offenses</span>
          </div>

          <div className="dash-stat-card triple-riding-card">
            <div className="stat-glow"></div>
            <div className="stat-header">
              <Bike className="stat-icon" />
              <span className="stat-title">Triple Riding</span>
            </div>
            <span className="stat-number">{dashboardStats.triple_riding}</span>
            <span className="stat-desc">Motorcycle Overloads</span>
          </div>

          {/* Illegal Parking stat card is removed */}

          <div className="dash-stat-card wrong-side-card">
            <div className="stat-glow"></div>
            <div className="stat-header">
              <Sliders className="stat-icon" />
              <span className="stat-title">Wrong Side</span>
            </div>
            <span className="stat-number">{dashboardStats.wrong_side || 0}</span>
            <span className="stat-desc">Opposing Lane Offenses</span>
          </div>

          <div className="dash-stat-card signal-jump-card">
            <div className="stat-glow"></div>
            <div className="stat-header">
              <Activity className="stat-icon" />
              <span className="stat-title">Signal Jumps</span>
            </div>
            <span className="stat-number">{dashboardStats.signal_jump || 0}</span>
            <span className="stat-desc">Red Light Violations</span>
          </div>
        </div>

        {/* Dynamic Charts Grid */}
        <div className="dashboard-charts-grid">
          {/* Trend Chart */}
          <div className="glass-card chart-card">
            <h3 className="results-title" style={{ fontSize: "1.05rem", borderBottom: "none", paddingBottom: 0 }}>
              <TrendingUp size={18} style={{ color: "hsl(var(--accent-cyan))" }} />
              Violation Rate Trend
            </h3>
            <div style={{ marginTop: "1rem", flex: 1, display: "flex", alignItems: "center" }}>
              <DashboardTrendChart data={trendsData} />
            </div>
          </div>

          {/* Heatmap Chart */}
          <div className="glass-card chart-card">
            <h3 className="results-title" style={{ fontSize: "1.05rem", borderBottom: "none", paddingBottom: 0 }}>
              <Activity size={18} style={{ color: "hsl(var(--color-danger))" }} />
              Smart City Violation Heatmap
            </h3>
            <div style={{ marginTop: "1rem", flex: 1, display: "flex", alignItems: "center" }}>
              <ViolationHeatmap data={heatmapData} />
            </div>
          </div>

          {/* Congestion Metrics Card */}
          <div className="glass-card chart-card" style={{ gridColumn: "span 1" }}>
            <h3 className="results-title" style={{ fontSize: "1.05rem", borderBottom: "none", paddingBottom: 0 }}>
              <Clock size={18} style={{ color: "hsl(var(--accent-amber))" }} />
              Dynamic Congestion Aggregates
            </h3>
            <div className="congestion-stats-content">
              <div className="metric-circle-row">
                <div className="metric-circle-container">
                  <div className="metric-circle">
                    <span className="metric-number">{congestionStats.avg_congestion}%</span>
                  </div>
                  <span className="metric-label">Avg Congestion</span>
                </div>
                <div className="metric-circle-container">
                  <div className="metric-circle peak">
                    <span className="metric-number">{congestionStats.max_congestion}%</span>
                  </div>
                  <span className="metric-label">Peak Congestion</span>
                </div>
              </div>
              <div className="metadata-grid" style={{ gridTemplateColumns: "1fr", marginTop: "1rem" }}>
                <div className="metadata-box" style={{ textAlign: "center" }}>
                  <span className="metadata-label">Avg Vehicle count per scan</span>
                  <span className="metadata-value">{congestionStats.avg_vehicles} Vehicles</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Search and Table Area */}
        <div className="glass-card dashboard-table-card">
          <div className="dashboard-table-header">
            <h3 className="results-title" style={{ borderBottom: "none", paddingBottom: 0 }}>
              <Database size={20} style={{ color: "hsl(var(--accent-cyan))" }} />
              Database Evidence Log Registry
            </h3>
            
            {/* Search Bar */}
            <div className="search-bar-wrapper">
              <input 
                type="text" 
                placeholder="Search by Vehicle Number..." 
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="search-input"
              />
            </div>
          </div>

          {dashboardLoading ? (
            <div className="dashboard-loading">
              <div className="pulse-dot"></div>
              <span>QUERYING SQL RECORDS...</span>
            </div>
          ) : (
            <div style={{ overflowX: "auto" }}>
              <table className="evidence-table">
                <thead>
                  <tr>
                    <th>Evidence ID</th>
                    <th>Vehicle Number</th>
                    <th>Violation Type</th>
                    <th>Risk Level</th>
                    <th style={{ textAlign: "right" }}>Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {dashboardRecords.map((rec) => {
                    const isExpanded = expandedRowId === rec.evidence_id;
                    const riskColors = {
                      "High": "hsl(var(--color-danger))",
                      "Medium": "hsl(var(--color-warning))",
                      "Low": "hsl(var(--accent-cyan))"
                    };
                    const riskColor = riskColors[rec.risk_level] || "hsl(var(--text-muted))";

                    return (
                      <React.Fragment key={rec.evidence_id}>
                        <tr 
                          className={`evidence-row clickable-row ${isExpanded ? "expanded-header" : ""}`}
                          onClick={() => setExpandedRowId(isExpanded ? null : rec.evidence_id)}
                          style={{ cursor: "pointer" }}
                        >
                          <td className="evidence-id-cell">{rec.evidence_id}</td>
                          <td className="evidence-plate-cell">
                            <div>{rec.vehicle_number}</div>
                            {rec.confidence !== undefined && (
                              <div style={{ fontSize: "0.75rem", color: "hsl(var(--text-muted))", marginTop: "0.15rem" }}>
                                Confidence: {Math.round(rec.confidence * 100)}%
                              </div>
                            )}
                          </td>
                          <td>
                            <span className="violation-pill alert">
                              {rec.violation_type}
                            </span>
                          </td>
                          <td>
                            <span className="risk-level-badge" style={{ 
                              color: riskColor,
                              border: `1px solid ${riskColor}`,
                              background: `rgba(${rec.risk_level === 'High' ? '239, 68, 68' : rec.risk_level === 'Medium' ? '234, 179, 8' : '14, 165, 233'}, 0.08)`,
                              padding: "0.15rem 0.5rem",
                              borderRadius: "4px",
                              fontSize: "0.75rem",
                              fontWeight: "600",
                              textTransform: "uppercase"
                            }}>
                              {rec.risk_level || "Medium"}
                            </span>
                          </td>
                          <td style={{ textAlign: "right", color: "hsl(var(--text-muted))", fontSize: "0.85rem" }}>
                            {formatIsoTimestamp(rec.timestamp)}
                          </td>
                        </tr>
                        {isExpanded && (
                          <tr className="expanded-row-details-tr">
                            <td colSpan={5} className="expanded-details-cell" style={{ padding: 0 }}>
                              <div className="expanded-details-container fade-in">
                                <div className="expanded-details-text">
                                  <h4 style={{ fontSize: "1.05rem", color: "hsl(var(--accent-cyan))", marginBottom: "0.75rem", fontFamily: "var(--font-display)" }}>
                                    Violation Details Summary
                                  </h4>
                                  <div className="details-grid">
                                    <div className="detail-item">
                                      <span className="detail-label">Evidence ID</span>
                                      <span className="detail-value text-red">{rec.evidence_id}</span>
                                    </div>
                                    <div className="detail-item">
                                      <span className="detail-label">Vehicle License Plate</span>
                                      <span className="detail-value text-gold">
                                        {rec.vehicle_number}
                                        {rec.confidence !== undefined && (
                                          <span style={{ fontSize: "0.8rem", color: "hsl(var(--text-muted))", marginLeft: "0.5rem" }}>
                                            ({Math.round(rec.confidence * 100)}% Conf)
                                          </span>
                                        )}
                                      </span>
                                    </div>
                                    <div className="detail-item">
                                      <span className="detail-label">Violation Category</span>
                                      <span className="detail-value">{rec.violation_type}</span>
                                    </div>
                                    <div className="detail-item">
                                      <span className="detail-label">Risk Severity</span>
                                      <span className="detail-value" style={{ color: riskColor, fontWeight: "700" }}>{rec.risk_level || "Medium"}</span>
                                    </div>
                                    <div className="detail-item">
                                      <span className="detail-label">Recorded Timestamp</span>
                                      <span className="detail-value">{formatIsoTimestamp(rec.timestamp)}</span>
                                    </div>
                                  </div>
                                  <div style={{ marginTop: "1.25rem" }}>
                                    <button 
                                      type="button" 
                                      className="btn btn-primary"
                                      onClick={() => handleOpenChallan(rec)}
                                      style={{ padding: "0.45rem 1rem", fontSize: "0.85rem" }}
                                    >
                                      Generate e-Challan Receipt
                                    </button>
                                  </div>
                                </div>
                                <div className="expanded-details-image">
                                  {rec.annotated_image ? (
                                    <img 
                                      src={rec.annotated_image} 
                                      alt="Annotated Evidence" 
                                      className="evidence-expanded-img" 
                                    />
                                  ) : (
                                    <div className="no-image-placeholder">
                                      <span>Evidence photo not captured</span>
                                    </div>
                                  )}
                                </div>
                              </div>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
                    );
                  })}
                  {dashboardRecords.length === 0 && (
                    <tr>
                      <td colSpan={5} style={{ textAlign: "center", padding: "3rem", color: "hsl(var(--text-muted))" }}>
                        No matching evidence logs found in SQLite registry.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    )}

    {/* e-Challan Preview Modal */}
    {selectedChallan && (
      <div className="modal-overlay fade-in" onClick={handleCloseChallan} style={{
        position: "fixed",
        top: 0,
        left: 0,
        width: "100%",
        height: "100%",
        backgroundColor: "rgba(2, 6, 23, 0.85)",
        backdropFilter: "blur(8px)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 9999,
        padding: "1rem"
      }}>
        <div className="challan-modal-card glass-card" onClick={(e) => e.stopPropagation()} style={{
          maxWidth: "600px",
          width: "100%",
          backgroundColor: "rgba(13, 20, 35, 0.95)",
          border: "1px solid rgba(255, 215, 0, 0.25)",
          boxShadow: "0 0 30px rgba(255, 215, 0, 0.1)",
          padding: "2rem",
          display: "flex",
          flexDirection: "column",
          gap: "1.5rem",
          position: "relative",
          maxHeight: "90vh",
          overflowY: "auto"
        }}>
          {/* Stamp Glow */}
          <div style={{
            position: "absolute",
            top: "1.5rem",
            right: "2rem",
            border: "3px double #ef4444",
            borderRadius: "4px",
            padding: "0.25rem 0.75rem",
            color: "#ef4444",
            fontWeight: "800",
            fontFamily: "monospace",
            fontSize: "0.85rem",
            textTransform: "uppercase",
            transform: "rotate(8deg)",
            userSelect: "none"
          }}>
            DEMO ONLY
          </div>

          {/* Header */}
          <div style={{ borderBottom: "1px solid hsl(var(--border-color))", paddingBottom: "1rem" }}>
            <h2 style={{ fontSize: "1.4rem", color: "gold", fontFamily: "var(--font-display)", display: "flex", alignItems: "center", gap: "0.5rem", margin: 0 }}>
              TRAFFIC VIOLATION E-CHALLAN
            </h2>
            <span style={{ fontSize: "0.75rem", color: "hsl(var(--text-muted))", letterSpacing: "0.05em" }}>
              MINISTRY OF ROAD TRANSPORT & HIGHWAYS (SIMULATED)
            </span>
          </div>

          {/* Challan Info Sheet */}
          <div className="printable-challan-sheet" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
            
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.25rem", fontSize: "0.9rem" }}>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.15rem" }}>
                <span style={{ fontSize: "0.72rem", color: "hsl(var(--text-muted))", textTransform: "uppercase" }}>Challan / Evidence ID</span>
                <span style={{ fontFamily: "monospace", fontWeight: "700", color: "#ef4444" }}>{selectedChallan.evidence_id}</span>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.15rem" }}>
                <span style={{ fontSize: "0.72rem", color: "hsl(var(--text-muted))", textTransform: "uppercase" }}>Vehicle Plate Number</span>
                <span style={{ fontFamily: "monospace", fontWeight: "700", color: "gold" }}>
                  {selectedChallan.vehicle_number}
                </span>
                {selectedChallan.confidence !== undefined && (
                  <span style={{ fontSize: "0.75rem", color: "hsl(var(--text-muted))" }}>
                    Confidence: {Math.round(selectedChallan.confidence * 100)}%
                  </span>
                )}
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.15rem" }}>
                <span style={{ fontSize: "0.72rem", color: "hsl(var(--text-muted))", textTransform: "uppercase" }}>Violation Category</span>
                <span style={{ fontWeight: "700" }}>{selectedChallan.violation_type}</span>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.15rem" }}>
                <span style={{ fontSize: "0.72rem", color: "hsl(var(--text-muted))", textTransform: "uppercase" }}>Legislation Code</span>
                <span style={{ fontFamily: "monospace", fontWeight: "600" }}>{getFineAmount(selectedChallan.violation_type).code}</span>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.15rem" }}>
                <span style={{ fontSize: "0.72rem", color: "hsl(var(--text-muted))", textTransform: "uppercase" }}>Date and Time</span>
                <span>{formatIsoTimestamp(selectedChallan.timestamp)}</span>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.15rem" }}>
                <span style={{ fontSize: "0.72rem", color: "hsl(var(--text-muted))", textTransform: "uppercase" }}>Fine Amount</span>
                <span style={{ fontWeight: "800", color: "hsl(var(--color-danger))", fontSize: "1.1rem" }}>
                  ₹{getFineAmount(selectedChallan.violation_type).amount}
                </span>
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: "0.15rem", fontSize: "0.9rem", borderTop: "1px dashed rgba(255, 255, 255, 0.05)", paddingTop: "0.75rem" }}>
              <span style={{ fontSize: "0.72rem", color: "hsl(var(--text-muted))", textTransform: "uppercase" }}>Detected Location</span>
              <span style={{ fontWeight: "600" }}>{getMockLocation(selectedChallan.evidence_id)}</span>
            </div>

            {/* Evidence Bounding Box Crop preview */}
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem", borderTop: "1px dashed rgba(255, 255, 255, 0.05)", paddingTop: "0.75rem" }}>
              <span style={{ fontSize: "0.72rem", color: "hsl(var(--text-muted))", textTransform: "uppercase" }}>Visual Bounding Evidence</span>
              <div style={{
                width: "100%",
                maxHeight: "180px",
                overflow: "hidden",
                borderRadius: "0.5rem",
                background: "#020617",
                border: "1px solid hsl(var(--border-color))",
                display: "flex",
                alignItems: "center",
                justifyContent: "center"
              }}>
                {selectedChallan.annotated_image ? (
                  <img src={selectedChallan.annotated_image} alt="Evidence Crop" style={{ maxWidth: "100%", maxHeight: "180px", objectFit: "contain" }} />
                ) : (
                  <span style={{ padding: "2rem", color: "hsl(var(--text-muted))", fontSize: "0.85rem" }}>No Visual Archive Captured</span>
                )}
              </div>
            </div>

          </div>

          {/* Actions */}
          <div style={{ display: "flex", justifyContent: "flex-end", gap: "1rem", borderTop: "1px solid hsl(var(--border-color))", paddingTop: "1.25rem", flexWrap: "wrap" }}>
            <button className="btn btn-secondary" onClick={handleCloseChallan}>
              Close
            </button>
            <button className="btn btn-secondary btn-icon" onClick={() => window.print()}>
              <FileText size={16} />
              Print Receipt
            </button>
            <button className="btn btn-primary btn-icon" onClick={() => {
              const text = `
=========================================
      SIMULATED E-CHALLAN INVOICE
=========================================
Challan ID:     ${selectedChallan.evidence_id}
Vehicle Plate:  ${selectedChallan.vehicle_number}
Violation Type: ${selectedChallan.violation_type}
Law Code:       ${getFineAmount(selectedChallan.violation_type).code}
Timestamp:      ${formatIsoTimestamp(selectedChallan.timestamp)}
Location:       ${getMockLocation(selectedChallan.evidence_id)}
Fine Amount:    INR ${getFineAmount(selectedChallan.violation_type).amount}
-----------------------------------------
Status: PENDING GENERATION
This is a demonstration receipt for Flipkart Gridlock 2.0.
=========================================
`;
              const element = document.createElement("a");
              const file = new Blob([text], {type: 'text/plain'});
              element.href = URL.createObjectURL(file);
              element.download = "challan_" + selectedChallan.evidence_id + ".txt";
              document.body.appendChild(element);
              element.click();
              document.body.removeChild(element);
            }}>
              <UploadCloud size={16} />
              Download PDF
            </button>
          </div>
        </div>
      </div>
    )}
  </main>

      {/* Footer Branding */}
      <footer className="app-footer">
        <p>&copy; {new Date().getFullYear()} SmartVision AI. All rights reserved.</p>
      </footer>
    </div>
  );
}
