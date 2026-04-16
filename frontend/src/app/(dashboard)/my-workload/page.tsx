"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/components/providers/AuthProvider";
import { useYearId } from "@/components/providers/YearProvider";
import { api, type AcademicDepartmentBreakdownItem, type MyWorkload } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from "recharts";

const BREAKDOWN_TEACHING = "hsl(172 66% 32%)";
const BREAKDOWN_RESEARCH = "hsl(217 70% 48%)";
const BREAKDOWN_ADMIN = "hsl(38 92% 48%)";

const formatNumber = (value: number) =>
  value.toLocaleString(undefined, {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });

export default function MyWorkloadPage() {
  const { token } = useAuth();
  const yearId = useYearId().yearId;
  const [data, setData] = useState<MyWorkload | null>(null);
  const [comparison, setComparison] = useState<AcademicDepartmentBreakdownItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || !yearId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([
      api.analytics.myWorkload(token, yearId),
      api.analytics.academicDepartmentBreakdown(token, yearId),
    ])
      .then(([workload, deptBreakdown]) => {
        setData(workload);
        setComparison(deptBreakdown);
        setError(null);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
  }, [token, yearId]);

  if (!yearId) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold">My Workload</h1>
        <p className="text-muted-foreground">Select an academic year in the header.</p>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold">My Workload</h1>
        <Card>
          <CardContent className="pt-6">
            <Skeleton className="h-64 w-full" />
          </CardContent>
        </Card>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold">My Workload</h1>
        <p className="text-destructive">{error}</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col gap-1">
        <h1 className="text-2xl font-semibold tracking-tight">My Workload</h1>
        <p className="text-sm text-muted-foreground">
          Compare your workload with your department using anonymised peer labels.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Department workload comparison</CardTitle>
              <p className="text-sm text-muted-foreground mt-1">Department comparison is anonymised.</p>
            </div>
            {data && (
              <Badge
                variant={
                  data.status === "OVERLOADED"
                    ? "overloaded"
                    : data.status === "UNDERLOADED"
                      ? "underloaded"
                      : "balanced"
                }
              >
                {data.status}
              </Badge>
            )}
          </CardHeader>
          <CardContent>
            {comparison.length > 0 ? (
              <ResponsiveContainer
                width="100%"
                height={Math.min(500, Math.max(280, comparison.length * 36))}
              >
                <BarChart
                  layout="vertical"
                  data={comparison}
                  margin={{ top: 8, right: 24, left: 8, bottom: 8 }}
                >
                  <XAxis type="number" />
                  <YAxis type="category" dataKey="label" width={90} tick={{ fontSize: 12 }} />
                  <Tooltip
                    cursor={{ fill: "transparent" }}
                    formatter={(value: number) => [`${formatNumber(value)} hrs`, undefined]}
                    contentStyle={{
                      backgroundColor: "hsl(var(--card))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: "var(--radius)",
                      boxShadow: "none",
                    }}
                    labelStyle={{ color: "hsl(var(--foreground))" }}
                  />
                  <Legend />
                  <Bar
                    dataKey="teaching_hours"
                    name="Teaching"
                    stackId="a"
                    fill={BREAKDOWN_TEACHING}
                    radius={[0, 4, 4, 0]}
                    stroke="none"
                    background={false}
                  />
                  <Bar
                    dataKey="research_hours"
                    name="Research"
                    stackId="a"
                    fill={BREAKDOWN_RESEARCH}
                    radius={0}
                    stroke="none"
                    background={false}
                  />
                  <Bar
                    dataKey="admin_hours"
                    name="Admin"
                    stackId="a"
                    fill={BREAKDOWN_ADMIN}
                    radius={[4, 0, 0, 4]}
                    stroke="none"
                    background={false}
                  />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-sm text-muted-foreground">No allocation for this year.</p>
            )}
          </CardContent>
        </Card>

        {data && (
          <Card>
            <CardHeader>
              <CardTitle>Capacity & utilisation</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Total hours</span>
                <span className="font-medium">{formatNumber(data.total_hours)}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Capacity</span>
                <span className="font-medium">{formatNumber(data.capacity_hours)}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Utilisation</span>
                <span className="font-medium">{formatNumber(data.utilisation)}%</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Difference</span>
                <span className={data.difference >= 0 ? "text-rose-600" : "text-amber-600"}>
                  {data.difference >= 0 ? "+" : ""}
                  {formatNumber(data.difference)} hrs
                </span>
              </div>
              <div className="pt-2">
                <div className="h-3 rounded-full bg-muted overflow-hidden">
                  <div
                    className="h-full rounded-full bg-primary transition-all"
                    style={{
                      width: `${Math.min(100, Math.max(0, data.utilisation))}%`,
                    }}
                  />
                </div>
                <p className="text-xs text-muted-foreground mt-1">0% — 100% — 110%</p>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
