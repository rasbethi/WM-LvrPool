"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/components/providers/AuthProvider";
import { useYearId } from "@/components/providers/YearProvider";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

const formatNumber = (val: number | string) => {
  return Number(val).toLocaleString(undefined, {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });
};

export default function MyModuleAssignmentsPage() {
  const { token, user } = useAuth();
  const yearId = useYearId().yearId;
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<Awaited<ReturnType<typeof api.analytics.myModuleAssignments>> | null>(
    null
  );

  useEffect(() => {
    if (!token || !yearId || user?.role !== "ACADEMIC") {
      setLoading(false);
      setData(null);
      return;
    }
    setLoading(true);
    setError(null);
    api.analytics
      .myModuleAssignments(token, yearId)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
  }, [token, yearId, user?.role]);

  if (!user || user.role !== "ACADEMIC") {
    return (
      <p className="text-muted-foreground">This page is for academic staff only.</p>
    );
  }

  if (!yearId) {
    return (
      <p className="text-muted-foreground">Select an academic year in the header.</p>
    );
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">My module assignments</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Hours assigned to you from module workload planning (separate from your overall workload allocation).
        </p>
      </div>

      {error && (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Summary</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <Skeleton className="h-10 w-48" />
          ) : data ? (
            <p className="text-lg">
              Total assigned teaching hours (module planning):{" "}
              <span className="font-semibold text-primary">{formatNumber(data.total_assigned_teaching_hours)}</span>
            </p>
          ) : null}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Assignments</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <Skeleton className="h-32 w-full" />
          ) : !data || data.assignments.length === 0 ? (
            <p className="text-sm text-muted-foreground">No module assignments for this year.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left">
                    <th className="p-2">Module</th>
                    <th className="p-2">Semester</th>
                    <th className="p-2 text-right">Your hours</th>
                    <th className="p-2 text-right">Offering required</th>
                  </tr>
                </thead>
                <tbody>
                  {data.assignments.map((row) => (
                    <tr key={row.id} className="border-b border-border/60">
                      <td className="p-2">
                        {row.module_code ? `${row.module_code} — ` : ""}
                        {row.module_name}
                      </td>
                      <td className="p-2">{row.semester || "—"}</td>
                      <td className="p-2 text-right">{formatNumber(row.assigned_hours)}</td>
                      <td className="p-2 text-right text-muted-foreground">{formatNumber(row.offering_required_hours)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
