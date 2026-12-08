export function MetricCard({ label, value, helper, icon: Icon, tone = "cyan" }) {
  const toneStyles = {
    cyan: "border-cyanEdge/25 bg-cyanEdge/10 text-cyanEdge",
    lime: "border-limeSignal/25 bg-limeSignal/10 text-limeSignal",
    violet: "border-violetEdge/25 bg-violetEdge/10 text-violetEdge",
    amber: "border-amberSignal/25 bg-amberSignal/10 text-amberSignal",
    rose: "border-roseEdge/25 bg-roseEdge/10 text-roseEdge",
  };

  return (
    <article className="glass-panel rounded-xl p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-black uppercase tracking-wider text-white/50">{label}</span>
        {Icon && (
          <span className={`grid h-8 w-8 place-items-center rounded-lg border ${toneStyles[tone] || toneStyles.cyan}`}>
            <Icon className="h-4 w-4" />
          </span>
        )}
      </div>
      <p className="mt-2 text-2xl font-black tracking-tight text-white">{value}</p>
      {helper && <p className="mt-1 text-xs text-white/55">{helper}</p>}
    </article>
  );
}
