import React from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Bars, Card, Note, Page, useLoad } from "../ui";

export default function Audience() {
  const L = useLoad<any>("/api/audience"); const a = L.data;
  return (
    <Page title="Audience (aggregate)" load={L}>
      {a && (<div className="space-y-3">
        <Note>{a.note}</Note>
        <div className="grid gap-3 md:grid-cols-2">
          <Card title="Languages / scripts"><Bars rows={Object.entries(a.languages).sort((x: any, y: any) => y[1] - x[1]) as any} /></Card>
          <Card title="Interests (topic keywords)"><Bars rows={Object.entries(a.interests).sort((x: any, y: any) => y[1] - x[1]) as any} color="bg-emerald-600" /></Card>
        </div>
        {a.languages_detailed && (
          <Card title="Detected languages (all languages, auto-detected)">
            <Bars rows={Object.entries(a.languages_detailed).sort((x: any, y: any) => y[1] - x[1]) as any} color="bg-violet-600" />
          </Card>
        )}
        <Card title="Posting activity by hour (UTC)">
          <div style={{ height: 220 }}>
            <ResponsiveContainer><BarChart data={a.active_hours_utc}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="hour" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="posts" fill="#22d3ee" /></BarChart></ResponsiveContainer>
          </div>
        </Card>
      </div>)}
    </Page>
  );
}
