import { motion } from "framer-motion";
import { useState, useEffect } from "react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart } from "recharts";
import { ChickenMascot } from "@/components/KampungIllustrations";
import { Newspaper, CloudSun, TrendingUp, Truck } from "lucide-react";
import { usePersona } from "@/lib/PersonaContext";

const API_BASE_URL = import.meta.env.VITE_API_URL || "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io";

const defaultPriceData = [
  { week: "W1", price: 4.05, low: 3.85, high: 4.25 },
  { week: "W2", price: 4.12, low: 3.90, high: 4.35 },
  { week: "W3", price: 4.08, low: 3.82, high: 4.30 },
  { week: "W4", price: 4.20, low: 3.95, high: 4.45 },
  { week: "W5", price: 4.18, low: 3.88, high: 4.48 },
  { week: "W6", price: 4.25, low: 3.92, high: 4.55 },
  { week: "W7", price: 4.30, low: 3.98, high: 4.60 },
  { week: "W8", price: 4.22, low: 3.90, high: 4.50 },
];

const reasons = [
  { icon: CloudSun, title: "Festive Season", text: "Festive season demand expected to rise 15% 🎉", color: "bg-primary/20", url: "#" },
  { icon: TrendingUp, title: "Feed Costs", text: "Feed costs stable — corn prices holding steady 🌽", color: "bg-secondary", url: "#" },
  { icon: Truck, title: "Transport", text: "Transport fuel costs down 5% this month 🚛", color: "bg-accent/40", url: "#" },
  { icon: Newspaper, title: "Subsidy", text: "Government subsidy announcement expected next week 📰", color: "bg-muted", url: "#" },
];

const MarketInsights = () => {
const {
      targetDate,
      marketData,
      hasSimulated,
      isSimulating,
      runSimulation
  } = usePersona();

  // Local state purely for rendering derived from the persistent marketData
  const [priceData, setPriceData] = useState(defaultPriceData);
  const [newsInsights, setNewsInsights] = useState(reasons);
  const [llmEvaluation, setLlmEvaluation] = useState<string | null>(null);
  const [llmEvaluationBullets, setLlmEvaluationBullets] = useState<string | null>(null);
  const [insightMode, setInsightMode] = useState<"prediction" | "backtest">("prediction");
  const [isInsightsLoading, setIsInsightsLoading] = useState(false);
  const [analysisView, setAnalysisView] = useState<"paragraph" | "bullets">("paragraph");
  const [spreadStats, setSpreadStats] = useState({ avg: 0, max: 0, min: 0 });

  const normalizeParagraph = (text: string | null) => {
    if (!text) return "";
    const trimmed = text.trim();
    if (!trimmed) return "";
    return /[.!?]$/.test(trimmed) ? trimmed : `${trimmed}...`;
  };

  const buildSpreadExplanation = () => {
    if (!Number.isFinite(spreadStats.avg) || spreadStats.avg <= 0 || priceData.length === 0) {
      return "The model's spread describes uncertainty around the median forecast. Wider bands mean higher risk and lower confidence in the price path.";
    }
    const first = priceData[0]?.spread ?? spreadStats.avg;
    const last = priceData[priceData.length - 1]?.spread ?? spreadStats.avg;
    const trend = last > first ? "widened" : last < first ? "tightened" : "stayed stable";
    return (
      `The model's spread describes uncertainty around the median forecast. Over the horizon, the band ${trend}, ` +
      `averaging RM ${spreadStats.avg.toFixed(2)} (min RM ${spreadStats.min.toFixed(2)}, max RM ${spreadStats.max.toFixed(2)}). ` +
      "Wider bands imply higher volatility risk and less confidence in the median path."
    );
  };

  const getAnalysisBullets = (text: string) => {
    if (!text) return [];
    const explicitBullets = text
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter((line) => line.startsWith("- "))
      .map((line) => line.replace(/^-\s+/, ""));
    if (explicitBullets.length > 0) return explicitBullets;

    return text
      .split(/(?<=[.!?])\s+/)
      .map((sentence) => sentence.trim())
      .filter((sentence) => sentence.length > 0);
  };

  // When component mounts or marketData changes, sync local state
  useEffect(() => {
    let isCancelled = false;
    const processData = async () => {
      if (marketData && hasSimulated) {
        // Clear previous insights briefly to show processing/loading state
        setNewsInsights([]);
        setIsInsightsLoading(true);

        const forecastArray = marketData.model_forecast || marketData.forecasts;

        if (forecastArray) {
            const mappedData = forecastArray.map((f: any, idx: number) => {
              const actualObj = marketData.ground_truth_reality?.find((gt: any) => gt.date === f.date);
              const spread = f.upper_90 - f.lower_10;
              return {
                week: `W${idx + 1}`,
                price: f.median_forecast,
                actual: actualObj ? actualObj.actual_price : null,
                low: f.lower_10,
                high: f.upper_90,
                spread,
                date: f.date
              };
            });
            setPriceData(mappedData);
            const spreads = mappedData.map((row) => row.spread).filter((v) => Number.isFinite(v));
            if (spreads.length > 0) {
              const sum = spreads.reduce((acc, v) => acc + v, 0);
              setSpreadStats({
                avg: sum / spreads.length,
                max: Math.max(...spreads),
                min: Math.min(...spreads),
              });
            }
        }

        if (marketData.xai_strategic_evaluation) {
          setLlmEvaluation(marketData.xai_strategic_evaluation);
        }
        if (marketData.xai_strategic_evaluation_bullets) {
          setLlmEvaluationBullets(marketData.xai_strategic_evaluation_bullets);
        }

        if (marketData.agentic_prior_news || marketData.agentic_reality_news) {
          const priorArticles = marketData.agentic_prior_news?.articles || [];
          const realityArticles = marketData.agentic_reality_news?.articles || [];
          let articlesToUse = insightMode === "prediction" ? priorArticles : realityArticles;
          let sampledArticles = [];
          if (articlesToUse.length > 4) {
            const step = Math.max(1, Math.floor(articlesToUse.length / 4));
            for(let j = 0; j < 4; j++) {
              sampledArticles.push(articlesToUse[Math.min(j * step, articlesToUse.length - 1)]);
            }
          } else {
            sampledArticles = articlesToUse;
          }

          if (sampledArticles.length > 0) {
            const processedNews = await Promise.all(sampledArticles.slice(0, 4).map(async (art: any, i: number) => {
              let display_text = art.title;
              try {
                // Call our new backend endpoint to summarize the news title and excerpt
                const res = await fetch(`${API_BASE_URL}/api/summarize-news`, {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ title: art.title, content: art.content || art.excerpt || art.snippet || "" })
                });
                if (res.ok) {
                  const data = await res.json();
                  display_text = data.summary;
                }
              } catch (e) {
                console.error("Failed to summarize news", e);
                // Fallback to title truncation if API fails
                display_text = art.title.length > 60 ? art.title.substring(0, 60) + "..." : art.title;
              }

              return {
                icon: Newspaper,
                title: art.title,
                text: `${display_text} 📰`,
                color: i % 2 === 0 ? "bg-primary/20" : "bg-secondary",
                url: art.url || art.source
              };
            }));
            
            if (!isCancelled) {
              setNewsInsights(processedNews);
              setIsInsightsLoading(false);
            }
          } else {
            if (!isCancelled) {
              setNewsInsights([{
                icon: Newspaper,
                title: "No Coverage Found",
                text: `No specific news articles were recorded for this ${insightMode} period. 📰`,
                color: "bg-muted",
                url: "#"
              }]);
              setIsInsightsLoading(false);
            }
          }
        } else {
          if (!isCancelled) setIsInsightsLoading(false);
        }
      }
    };
    processData();
    return () => { isCancelled = true; };
  }, [marketData, hasSimulated, insightMode]);

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
        <h1 className="font-handwriting text-3xl md:text-4xl font-bold">Market Insights 📊</h1>
        <p className="text-muted-foreground text-lg mt-1">What's happening in the chicken world today!</p>
        </div>
        <button
          onClick={() => runSimulation()}
          disabled={isSimulating || !targetDate}
          className="bg-primary hover:bg-primary/90 text-primary-foreground px-6 py-3 rounded-xl font-bold border-2 border-foreground shadow-sticker transition-transform hover:-translate-y-1 active:translate-y-0 disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {isSimulating ? (
            <>
              <span className="w-5 h-5 border-2 border-primary-foreground border-t-transparent rounded-full animate-spin"></span>
              Running Simulation...
            </>
          ) : (
            <>🚀 Analyze Market Conditions</>
          )}
        </button>
      </motion.div>

      {!hasSimulated ? (
        <motion.div
           initial={{ opacity: 0 }}
           animate={{ opacity: 1 }}
           className="w-full h-48 flex flex-col items-center justify-center border-2 border-dashed border-muted-foreground/30 rounded-storybook bg-card/50"
        >
          {isSimulating ? (
            <>
              <div className="text-4xl mb-4 animate-bounce">🐔</div>
              <p className="text-primary font-bold text-xl text-center max-w-md animate-pulse">
                Crunching Market Reality & Running Agentic AI...
              </p>
            </>
          ) : (
            <>
              <div className="text-4xl mb-4 grayscale opacity-50">🐔</div>
              <p className="text-muted-foreground font-semibold text-lg text-center max-w-md">
                Please set your target date in the header and click <br/><span className="text-foreground">🚀 Analyze Market Conditions</span><br/> to fetch AI insights.
              </p>
            </>
          )}
        </motion.div>
      ) : (
        <>
      {/* Price Spread Chart */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6"
      >
        <div className="flex items-center gap-3 mb-4">
          <ChickenMascot className="w-12 h-12" mood="happy" />
          <div>
            <h2 className="font-handwriting text-2xl font-bold">Price Spread Outlook (8 Weeks) 🐔</h2>
            <p className="text-sm text-muted-foreground">Range shows the likely band (10th to 90th percentile), not a precise price.</p>
          </div>
        </div>
        <ResponsiveContainer width="100%" height={280}>
          <AreaChart data={priceData}>
            <CartesianGrid strokeDasharray="5 5" stroke="#E8E0D0" />
            <XAxis dataKey="week" tick={{ fontFamily: "Quicksand", fontWeight: 600 }} />
            <YAxis domain={['auto', 'auto']} tick={{ fontFamily: "Quicksand", fontWeight: 600 }} tickFormatter={(v) => `RM${v}`} />
            <Tooltip
              contentStyle={{ borderRadius: "1.5rem", border: "2px solid #2D3436", fontFamily: "Quicksand", backgroundColor: "#fff" }}
              itemStyle={{ color: "#2D3436", fontWeight: "bold" }}
              formatter={(value: number, name: string) => {
                const label = name === "price" ? "Median (Context Only)" : name === "high" ? "Upper (90th)" : name === "low" ? "Lower (10th)" : "Actual Reality";
                return [`RM ${value.toFixed(2)}`, label];
              }}
              labelStyle={{ color: "#2D3436", fontWeight: "bold", marginBottom: "4px" }}
            />
            <Area type="monotone" dataKey="high" stroke="none" fill="#D1FAE5" fillOpacity={0.85} />
            <Area type="monotone" dataKey="low" stroke="none" fill="#FFFBEB" fillOpacity={1} />
            <Line type="monotone" dataKey="price" stroke="#FB923C" strokeWidth={2} strokeDasharray="4 4" dot={false} />
            <Line type="monotone" dataKey="actual" stroke="#10B981" strokeWidth={3} strokeDasharray="5 5" dot={false} />
          </AreaChart>
        </ResponsiveContainer>
        <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="rounded-storybook border-2 border-foreground/20 bg-background/50 p-3">
            <p className="text-xs uppercase tracking-wide text-muted-foreground">Average spread</p>
            <p className="text-lg font-semibold">RM {spreadStats.avg.toFixed(2)}</p>
          </div>
          <div className="rounded-storybook border-2 border-foreground/20 bg-background/50 p-3">
            <p className="text-xs uppercase tracking-wide text-muted-foreground">Max spread</p>
            <p className="text-lg font-semibold">RM {spreadStats.max.toFixed(2)}</p>
          </div>
          <div className="rounded-storybook border-2 border-foreground/20 bg-background/50 p-3">
            <p className="text-xs uppercase tracking-wide text-muted-foreground">Min spread</p>
            <p className="text-lg font-semibold">RM {spreadStats.min.toFixed(2)}</p>
          </div>
        </div>
      </motion.div>

      {/* Spread Width */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6"
      >
        <h2 className="font-handwriting text-2xl font-bold mb-4">Spread Width Over Time 🎯</h2>
        <ResponsiveContainer width="100%" height={220}>
          <LineChart data={priceData}>
            <CartesianGrid strokeDasharray="5 5" stroke="#E8E0D0" />
            <XAxis dataKey="week" tick={{ fontFamily: "Quicksand", fontWeight: 600 }} />
            <YAxis domain={['auto', 'auto']} tick={{ fontFamily: "Quicksand", fontWeight: 600 }} tickFormatter={(v) => `RM${v}`} />
            <Tooltip 
              contentStyle={{ borderRadius: "1.5rem", border: "2px solid #2D3436", fontFamily: "Quicksand", backgroundColor: "#fff" }} 
              itemStyle={{ color: "#2D3436", fontWeight: "bold" }}
              labelStyle={{ color: "#2D3436", fontWeight: "bold", marginBottom: "4px" }}
              formatter={(value: number) => [`RM ${value.toFixed(2)}`, "Spread Width"]}
            />
            <Line type="monotone" dataKey="spread" stroke="#0EA5E9" strokeWidth={3} dot={{ r: 4, fill: "#0EA5E9", stroke: "#2D3436", strokeWidth: 2 }} />
          </LineChart>
        </ResponsiveContainer>
      </motion.div>

      {/* Why This Price */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6"
      >
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-6 gap-4"><h2 className="font-handwriting text-2xl font-bold">Why This Price? 🤔</h2><div className="flex bg-background border-2 border-foreground/20 rounded-xl p-1"><button disabled={isInsightsLoading} onClick={() => setInsightMode("prediction")} className={`px-4 py-2 text-sm font-semibold rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed ${insightMode === "prediction" ? "bg-primary text-primary-foreground shadow-sm" : "hover:bg-foreground/5 text-foreground/70"}`}>Model Prediction (Prior News)</button><button disabled={isInsightsLoading} onClick={() => setInsightMode("backtest")} className={`px-4 py-2 text-sm font-semibold rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed ${insightMode === "backtest" ? "bg-primary text-primary-foreground shadow-sm" : "hover:bg-foreground/5 text-foreground/70"}`}>Reality Backtest (8-Week Horizon)</button></div></div>
        
        {(llmEvaluation || marketData?.agentic_prior_news?.llm_summary) && (
          <div className="mb-6 p-4 rounded-storybook bg-primary/10 border-2 border-primary/20">
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 mb-2">
              <h3 className="font-bold flex items-center gap-2">
                <span>🤖</span> AI Market Analysis
              </h3>
              <div className="flex bg-background border-2 border-foreground/20 rounded-xl p-1">
                <button
                  onClick={() => setAnalysisView("paragraph")}
                  className={`px-3 py-1 text-xs font-semibold rounded-lg transition-all ${analysisView === "paragraph" ? "bg-primary text-primary-foreground shadow-sm" : "hover:bg-foreground/5 text-foreground/70"}`}
                >
                  Full Paragraph
                </button>
                <button
                  onClick={() => setAnalysisView("bullets")}
                  className={`px-3 py-1 text-xs font-semibold rounded-lg transition-all ${analysisView === "bullets" ? "bg-primary text-primary-foreground shadow-sm" : "hover:bg-foreground/5 text-foreground/70"}`}
                >
                  Bullet Summary
                </button>
              </div>
            </div>
            {analysisView === "paragraph" ? (
              <div className="space-y-3">
                <p className="text-sm font-medium leading-relaxed whitespace-pre-line">
                  {normalizeParagraph(
                    insightMode === "backtest"
                      ? llmEvaluation
                      : marketData?.agentic_prior_news?.llm_summary || llmEvaluation
                  )}
                </p>
                <p className="text-sm font-medium leading-relaxed whitespace-pre-line">
                  {buildSpreadExplanation()}
                </p>
              </div>
            ) : (
              <ul className="text-sm font-medium leading-relaxed list-disc pl-5 space-y-1">
                {getAnalysisBullets(
                  insightMode === "backtest"
                    ? llmEvaluationBullets || llmEvaluation
                    : marketData?.agentic_prior_news?.llm_summary || llmEvaluation
                ).map((sentence, idx) => (
                  <li key={idx}>{sentence}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {isInsightsLoading ? (
          <div className="flex flex-col items-center justify-center p-8 bg-card/50 rounded-storybook border-2 border-dashed border-muted-foreground/30 h-48">
            <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin mb-4"></div>
            <p className="text-muted-foreground font-semibold animate-pulse">Summarizing news articles with Agentic AI...</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {newsInsights.map((r: any, i: number) => {
            if (r.url) {
              return (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.4 + i * 0.1 }}
                >
                  <a
                      href={r.url}
                      target="_blank"
                      rel="noreferrer"
                      className={`flex items-start gap-3 p-4 rounded-storybook border-2 border-foreground/20 cursor-pointer hover:shadow-md transition-all hover:-translate-y-1 ${r.color}`}
                    >
                      <r.icon className="w-6 h-6 shrink-0 mt-1" />
                      <div>
                        {r.title && <p className="font-heading font-semibold text-lg mb-1">{r.title}</p>}
                        <p className="font-body text-sm bg-background/50 p-2 rounded-lg mt-1">
                          {r.text}
                        </p>
                      </div>
                    </a>
                  </motion.div>
                );
              }
              return (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.4 + i * 0.1 }}
                >
                  <div className={`flex items-start gap-3 p-4 rounded-storybook border-2 border-foreground/20 ${r.color}`}>
                    <r.icon className="w-6 h-6 shrink-0 mt-1" />
                    <div>
                      {r.title && <p className="font-heading font-semibold text-lg mb-1">{r.title}</p>}
                      <p className="font-body text-sm bg-background/50 p-2 rounded-lg mt-1">
                        {r.text}
                      </p>
                    </div>
                  </div>
                </motion.div>
              )
            })}
        </div>        )}      </motion.div>
        </>
      )}
    </div>
  );
};

export default MarketInsights;






