"use client";

import { useEffect, useState, useMemo } from "react";
import { useAuth } from "@/components/providers/AuthProvider";
import { useYearId } from "@/components/providers/YearProvider";
import {
  api,
  type ModuleOffering,
  type TeachingAssignment,
  type Academic,
  type Eligibility,
  type Department,
  type Module,
  type AcademicYear,
} from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";

const formatNumber = (val: number | string) => {
  return Number(val).toLocaleString(undefined, {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });
};

const normalizeSemester = (value: string) => value.trim();

export default function ModuleWorkloadPlanningPage() {
  const { token, user } = useAuth();
  const yearId = useYearId().yearId;
  const [years, setYears] = useState<AcademicYear[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [modules, setModules] = useState<Module[]>([]);
  const [academics, setAcademics] = useState<Academic[]>([]);
  const [eligibilities, setEligibilities] = useState<Eligibility[]>([]);
  const [deptFilter, setDeptFilter] = useState<number | "">("");
  const [offerings, setOfferings] = useState<ModuleOffering[]>([]);
  const [assignments, setAssignments] = useState<TeachingAssignment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [newOffering, setNewOffering] = useState({
    module: 0,
    semester: "",
    required_hours: 0,
  });
  const [newAssignment, setNewAssignment] = useState({
    offering: 0,
    academic: 0,
    assigned_hours: 0,
  });

  const selectedYear = useMemo(() => years.find((y) => y.id === yearId), [years, yearId]);
  const isLocked = selectedYear?.is_locked ?? false;

  useEffect(() => {
    if (!token) return;
    api.years.list(token).then((r) => setYears(r.results || []));
    api.departments.list(token).then((r) => setDepartments(r.results || []));
    api.modules.list(token).then((r) => setModules(r.results || []));
    api.academics.list(token).then((r) => setAcademics(r.results || []));
    api.eligibility.list(token).then((r) => setEligibilities(r.results || []));
  }, [token]);

  const loadData = () => {
    if (!token || !yearId) {
      setOfferings([]);
      setAssignments([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    const opts = { year: yearId, dept: deptFilter || undefined };
    Promise.all([
      api.modulePlanning.listOfferings(token, opts),
      api.modulePlanning.listAssignments(token, opts),
    ])
      .then(([o, a]) => {
        setOfferings(o.results || []);
        setAssignments(a.results || []);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, [token, yearId, deptFilter]);

  const filteredModules = useMemo(() => {
    if (!deptFilter) return modules;
    return modules.filter((m) => m.department === deptFilter);
  }, [modules, deptFilter]);

  const moduleOfferings = useMemo(
    () => offerings.filter((o) => o.module === newOffering.module),
    [offerings, newOffering.module]
  );

  const existingSemesters = useMemo(
    () =>
      Array.from(
        new Set(
          moduleOfferings
            .map((o) => normalizeSemester(o.semester || ""))
            .filter((semester) => semester !== "")
        )
      ),
    [moduleOfferings]
  );

  const fullYearOffering = useMemo(
    () => moduleOfferings.find((o) => normalizeSemester(o.semester || "") === "") ?? null,
    [moduleOfferings]
  );

  const matchingOffering = useMemo(() => {
    if (!newOffering.module) return null;
    const semester = normalizeSemester(newOffering.semester);
    const exactMatch =
      moduleOfferings.find((o) => normalizeSemester(o.semester || "") === semester) ?? null;
    if (exactMatch) return exactMatch;

    // Allow converting a single full-year entry into a semester-specific one.
    if (
      semester !== "" &&
      fullYearOffering &&
      existingSemesters.length === 0 &&
      moduleOfferings.length === 1
    ) {
      return fullYearOffering;
    }

    return null;
  }, [moduleOfferings, newOffering.module, newOffering.semester, fullYearOffering, existingSemesters.length]);

  const matchingOfferingAssignedTotal = useMemo(() => {
    if (!matchingOffering) return 0;
    return Number(matchingOffering.total_assigned_hours || 0);
  }, [matchingOffering]);

  const conflictingOffering = useMemo(() => {
    if (!newOffering.module) return null;
    if (matchingOffering) return null;
    const semester = normalizeSemester(newOffering.semester);
    if (semester === "") {
      return moduleOfferings.find((o) => normalizeSemester(o.semester || "") !== "") ?? null;
    }
    return moduleOfferings.find((o) => normalizeSemester(o.semester || "") === "") ?? null;
  }, [matchingOffering, moduleOfferings, newOffering.module, newOffering.semester]);

  useEffect(() => {
    if (!newOffering.module) return;
    if (existingSemesters.length === 1 && normalizeSemester(newOffering.semester) === "") {
      setNewOffering((f) => ({ ...f, semester: existingSemesters[0] }));
    }
  }, [existingSemesters, newOffering.module, newOffering.semester]);

  const selectedOffering = useMemo(
    () => offerings.find((o) => o.id === newAssignment.offering),
    [offerings, newAssignment.offering]
  );

  const eligibleAcademicIds = useMemo(() => {
    if (!selectedOffering) return [];
    return eligibilities
      .filter((e) => e.module === selectedOffering.module)
      .map((e) => e.academic);
  }, [eligibilities, selectedOffering]);

  const eligibleAcademics = useMemo(() => {
    if (!selectedOffering) {
      return academics.filter((a) => a.is_active);
    }
    const allowed = new Set(eligibleAcademicIds);
    return academics.filter((a) => a.is_active && allowed.has(a.id));
  }, [academics, eligibleAcademicIds, selectedOffering]);

  useEffect(() => {
    if (newAssignment.academic && !eligibleAcademics.some((a) => a.id === newAssignment.academic)) {
      setNewAssignment((f) => ({ ...f, academic: 0 }));
    }
  }, [eligibleAcademics, newAssignment.academic]);

  useEffect(() => {
    if (!matchingOffering) return;
    setNewOffering((f) => {
      const normalizedSemester = normalizeSemester(f.semester);
      const targetSemester = normalizeSemester(matchingOffering.semester || "");
      const requiredHours = Number(matchingOffering.required_hours || 0);
      if (normalizedSemester === targetSemester && f.required_hours === requiredHours) {
        return f;
      }
      return {
        ...f,
        semester: matchingOffering.semester || f.semester,
        required_hours: requiredHours,
      };
    });
  }, [matchingOffering]);

  const createOffering = async () => {
    if (!token || !yearId || !newOffering.module) return;
    if (conflictingOffering) {
      setError(
        normalizeSemester(newOffering.semester) === ""
          ? "This module already has semester-specific teaching plan entries for the selected year. Delete/update those instead of adding a full-year entry."
          : "This module already has a full-year teaching plan entry for the selected year. Update/delete it before adding a semester-specific entry."
      );
      return;
    }
    if (matchingOffering && newOffering.required_hours < matchingOfferingAssignedTotal) {
      setError(
        `Required hours cannot be less than already assigned hours (${formatNumber(matchingOfferingAssignedTotal)}).`
      );
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const payload = {
        module: newOffering.module,
        academic_year: yearId,
        semester: normalizeSemester(newOffering.semester),
        required_hours: newOffering.required_hours,
      };
      if (matchingOffering) {
        await api.modulePlanning.updateOffering(token, matchingOffering.id, payload);
      } else {
        await api.modulePlanning.createOffering(token, payload);
      }
      setNewOffering({ module: 0, semester: "", required_hours: 0 });
      loadData();
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : matchingOffering
            ? "Failed to update offering"
            : "Failed to create offering"
      );
    } finally {
      setSaving(false);
    }
  };

  const createAssignment = async () => {
    if (!token || !newAssignment.offering || !newAssignment.academic) return;
    setSaving(true);
    setError(null);
    try {
      await api.modulePlanning.createAssignment(token, {
        offering: newAssignment.offering,
        academic: newAssignment.academic,
        assigned_hours: newAssignment.assigned_hours,
      });
      setNewAssignment({ offering: 0, academic: 0, assigned_hours: 0 });
      loadData();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create assignment");
    } finally {
      setSaving(false);
    }
  };

  const offeringOptions = offerings;

  if (!user || user.role !== "ADMIN") {
    return (
      <p className="text-muted-foreground">This page is only available to administrators.</p>
    );
  }

  if (!yearId) {
    return (
      <p className="text-muted-foreground">Select an academic year in the header to open teaching planning.</p>
    );
  }

  return (
    <div className="space-y-6 max-w-6xl">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Teaching Planning</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Define yearly teaching demand for catalog modules by setting required hours and assigning eligible
          academics. This is separate from the Module Catalog and from annual workload allocations on the
          Allocations page.
        </p>
      </div>

      {isLocked && (
        <p className="rounded-md border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-sm text-amber-800 dark:text-amber-200">
          This academic year is locked — module offerings and teaching assignments cannot be edited.
        </p>
      )}

      {error && (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      )}

      <div className="flex flex-wrap gap-3 items-end">
        <div>
          <Label>Department filter</Label>
          <select
            className="mt-1 rounded-md border border-input bg-background px-3 py-2 text-sm min-w-[180px]"
            value={deptFilter === "" ? "" : String(deptFilter)}
            onChange={(e) => setDeptFilter(e.target.value ? Number(e.target.value) : "")}
          >
            <option value="">All departments</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Add teaching plan entry</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3 items-end">
          <div>
            <Label>Module</Label>
            <select
              className="mt-1 rounded-md border border-input bg-background px-3 py-2 text-sm min-w-[220px] block"
              value={newOffering.module || ""}
              onChange={(e) => setNewOffering((f) => ({ ...f, module: Number(e.target.value) }))}
              disabled={isLocked}
            >
              <option value={0}>Select module…</option>
              {filteredModules.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.code ? `${m.code} — ` : ""}
                  {m.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <Label>Semester (optional)</Label>
            {existingSemesters.length > 0 ? (
              <select
                className="mt-1 w-32 rounded-md border border-input bg-background px-3 py-2 text-sm"
                value={newOffering.semester || existingSemesters[0]}
                onChange={(e) => setNewOffering((f) => ({ ...f, semester: e.target.value }))}
                disabled={isLocked}
              >
                {existingSemesters.map((semester) => (
                  <option key={semester} value={semester}>
                    {semester}
                  </option>
                ))}
              </select>
            ) : (
              <Input
                className="mt-1 w-32"
                placeholder={fullYearOffering ? "Convert to e.g. S1" : "e.g. S1"}
                value={newOffering.semester}
                onChange={(e) => setNewOffering((f) => ({ ...f, semester: e.target.value }))}
                disabled={isLocked}
              />
            )}
          </div>
          <div>
            <Label>Required hours</Label>
            <Input
              type="number"
              min={0}
              step={0.5}
              className="mt-1 w-28"
              value={newOffering.required_hours || ""}
              onChange={(e) =>
                setNewOffering((f) => ({ ...f, required_hours: Number(e.target.value) || 0 }))
              }
              disabled={isLocked}
            />
          </div>
          <Button
            onClick={createOffering}
            disabled={isLocked || saving || !newOffering.module || !!conflictingOffering}
          >
            {matchingOffering ? "Update offering" : "Add offering"}
          </Button>
          {matchingOffering && (
            <p className="text-xs text-muted-foreground">
              This module already has a teaching plan entry for the selected semester in {selectedYear?.label}. Saving
              here will update that entry instead of creating a duplicate.
            </p>
          )}
          {matchingOffering && (
            <p className="text-xs text-muted-foreground">
              Already assigned: {formatNumber(matchingOfferingAssignedTotal)} hours. Required hours must stay at or
              above that amount.
            </p>
          )}
          {fullYearOffering && !existingSemesters.length && normalizeSemester(newOffering.semester) !== "" && matchingOffering && (
            <p className="text-xs text-muted-foreground">
              The existing full-year entry will be converted to semester {normalizeSemester(newOffering.semester)}.
            </p>
          )}
          {existingSemesters.length > 0 && (
            <p className="text-xs text-muted-foreground">
              Existing semester names for this module are reused automatically to avoid duplicate entries.
            </p>
          )}
          {!matchingOffering && conflictingOffering && (
            <p className="text-xs text-destructive">
              {normalizeSemester(newOffering.semester) === ""
                ? "A semester-specific teaching plan already exists for this module in this year, so a full-year duplicate cannot be added."
                : "A full-year teaching plan already exists for this module in this year, so a semester-specific duplicate cannot be added."}
            </p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Teaching plan entries ({selectedYear?.label})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <Skeleton className="h-32 w-full" />
          ) : offerings.length === 0 ? (
            <p className="text-sm text-muted-foreground">No offerings for this year and filter.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left">
                    <th className="p-2">Module</th>
                    <th className="p-2">Semester</th>
                    <th className="p-2 text-right">Required</th>
                    <th className="p-2 text-right">Assigned</th>
                    <th className="p-2 text-right">Remaining</th>
                    <th className="p-2 w-24" />
                  </tr>
                </thead>
                <tbody>
                  {offerings.map((o) => (
                    <tr key={o.id} className="border-b border-border/60">
                      <td className="p-2">
                        {o.module_detail?.code ? `${o.module_detail.code} — ` : ""}
                        {o.module_detail?.name ?? `#${o.module}`}
                      </td>
                      <td className="p-2">{o.semester || "—"}</td>
                      <td className="p-2 text-right">{formatNumber(o.required_hours)}</td>
                      <td className="p-2 text-right">{formatNumber(o.total_assigned_hours)}</td>
                      <td className="p-2 text-right">{formatNumber(o.remaining_hours)}</td>
                      <td className="p-2">
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={isLocked}
                          onClick={async () => {
                            if (isLocked || !confirm("Delete this offering and its assignments?")) return;
                            try {
                              await api.modulePlanning.deleteOffering(token!, o.id);
                              loadData();
                            } catch (e) {
                              setError(e instanceof Error ? e.message : "Delete failed");
                            }
                          }}
                        >
                          Delete
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Add academic teaching assignment</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3 items-end">
          <div>
            <Label>Offering</Label>
            <select
              className="mt-1 rounded-md border border-input bg-background px-3 py-2 text-sm min-w-[260px] block"
              value={newAssignment.offering || ""}
              onChange={(e) =>
                setNewAssignment((f) => ({ ...f, offering: Number(e.target.value) }))
              }
              disabled={isLocked}
            >
              <option value={0}>Select offering…</option>
              {offeringOptions.map((o) => (
                <option key={o.id} value={o.id}>
                  {(o.module_detail?.code || "") + " " + (o.module_detail?.name || "")} {o.semester ? `(${o.semester})` : ""}
                </option>
              ))}
            </select>
          </div>
          <div>
            <Label>Academic</Label>
            <select
              className="mt-1 rounded-md border border-input bg-background px-3 py-2 text-sm min-w-[200px] block"
              value={newAssignment.academic || ""}
              onChange={(e) =>
                setNewAssignment((f) => ({ ...f, academic: Number(e.target.value) }))
              }
              disabled={isLocked}
            >
              <option value={0}>
                {selectedOffering ? "Select eligible academic…" : "Select offering first…"}
              </option>
              {eligibleAcademics.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.full_name}
                </option>
              ))}
            </select>
            {selectedOffering && (
              <p className="mt-1 text-xs text-muted-foreground">
                Only academics with eligibility for this module can be assigned.
              </p>
            )}
            {selectedOffering && eligibleAcademics.length === 0 && (
              <p className="mt-1 text-xs text-destructive">
                No eligible academics found for this module. Add eligibility in the Academics page first.
              </p>
            )}
          </div>
          <div>
            <Label>Hours</Label>
            <Input
              type="number"
              min={0}
              step={0.5}
              className="mt-1 w-24"
              value={newAssignment.assigned_hours || ""}
              onChange={(e) =>
                setNewAssignment((f) => ({ ...f, assigned_hours: Number(e.target.value) || 0 }))
              }
              disabled={isLocked}
            />
          </div>
          <Button
            onClick={createAssignment}
            disabled={
              isLocked ||
              saving ||
              !newAssignment.offering ||
              !newAssignment.academic ||
              eligibleAcademics.length === 0
            }
          >
            Assign
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Teaching assignments</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <Skeleton className="h-24 w-full" />
          ) : assignments.length === 0 ? (
            <p className="text-sm text-muted-foreground">No assignments yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left">
                    <th className="p-2">Module</th>
                    <th className="p-2">Academic</th>
                    <th className="p-2 text-right">Hours</th>
                    <th className="p-2 w-24" />
                  </tr>
                </thead>
                <tbody>
                  {assignments.map((t) => (
                    <tr key={t.id} className="border-b border-border/60">
                      <td className="p-2">
                        {t.offering_detail?.module_detail?.name ?? `Offering #${t.offering}`}
                      </td>
                      <td className="p-2">{t.academic_detail?.full_name ?? `#${t.academic}`}</td>
                      <td className="p-2 text-right">{formatNumber(t.assigned_hours)}</td>
                      <td className="p-2">
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={isLocked}
                          onClick={async () => {
                            if (isLocked || !confirm("Remove this assignment?")) return;
                            try {
                              await api.modulePlanning.deleteAssignment(token!, t.id);
                              loadData();
                            } catch (e) {
                              setError(e instanceof Error ? e.message : "Delete failed");
                            }
                          }}
                        >
                          Remove
                        </Button>
                      </td>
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
