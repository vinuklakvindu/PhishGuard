import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

// Every chart shows one series, so it is drawn in the text ink and needs no legend.
const axis = {
  stroke: 'var(--line)',
  tick: { fill: 'var(--muted)', fontSize: 12 },
  tickLine: false,
};
const tooltip = {
  contentStyle: {
    background: 'var(--surface)',
    border: '1px solid var(--line)',
    borderRadius: 8,
    color: 'var(--ink)',
  },
  itemStyle: { color: 'var(--ink)' },
};

const shortDate = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });

/** The same numbers as a table, for screen readers. */
function DataTable({ caption, rows }: { caption: string; rows: [string, number][] }) {
  return (
    <div className="sr-only">
      <table>
        <caption>{caption}</caption>
        <tbody>
          {rows.map(([label, value]) => (
            <tr key={label}>
              <th scope="row">{label}</th>
              <td>{value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ScansOverTime({ data }: { data: { date: string; total: number }[] }) {
  return (
    <>
      <div className="h-56" aria-hidden>
        <ResponsiveContainer>
          <LineChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -24 }}>
            <CartesianGrid stroke="var(--line)" vertical={false} />
            <XAxis dataKey="date" tickFormatter={shortDate} minTickGap={32} {...axis} />
            <YAxis allowDecimals={false} axisLine={false} {...axis} />
            <Tooltip {...tooltip} labelFormatter={shortDate} />
            <Line
              isAnimationActive={false}
              dataKey="total"
              name="Scans"
              stroke="var(--ink)"
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <DataTable caption="Scans per day" rows={data.map((d) => [d.date, d.total])} />
    </>
  );
}

export function CountBars({
  data,
  caption,
}: {
  data: { name: string; count: number }[];
  caption: string;
}) {
  return (
    <>
      <div style={{ height: data.length * 36 + 16 }} aria-hidden>
        <ResponsiveContainer>
          <BarChart
            data={data}
            layout="vertical"
            margin={{ top: 0, right: 40, bottom: 0, left: 0 }}
          >
            <XAxis type="number" hide allowDecimals={false} />
            <YAxis type="category" dataKey="name" width={140} axisLine={false} {...axis} />
            <Tooltip {...tooltip} cursor={{ fill: 'var(--subtle)' }} />
            <Bar
              isAnimationActive={false}
              dataKey="count"
              name="Scans"
              fill="var(--ink)"
              radius={[0, 4, 4, 0]}
              barSize={14}
            >
              <LabelList dataKey="count" position="right" fill="var(--ink)" fontSize={12} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <DataTable caption={caption} rows={data.map((d) => [d.name, d.count])} />
    </>
  );
}
