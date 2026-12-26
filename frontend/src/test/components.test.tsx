import React from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { StatusBadge } from "@/components/ui/status-badge";
import { EmptyState } from "@/components/ui/primitives";
import { formatBytes } from "@/lib/utils";

describe("PROJECT Ω UI primitives", () => {
  it("renders honest capability badges cleanly", () => {
    render(
      <div>
        <StatusBadge status="implemented" />
        <StatusBadge status="experimental" />
        <StatusBadge status="planned" />
        <StatusBadge status="unavailable" />
      </div>
    );
    expect(screen.getByText("Implemented")).toBeInTheDocument();
    expect(screen.getByText("Experimental")).toBeInTheDocument();
    expect(screen.getByText("Planned")).toBeInTheDocument();
    expect(screen.getByText("Unavailable")).toBeInTheDocument();
  });

  it("renders workflow status badges human-readably", () => {
    render(<StatusBadge status="waiting_for_approval" />);
    expect(screen.getByText("waiting for approval")).toBeInTheDocument();
  });

  it("renders empty state title and description", () => {
    render(<EmptyState title="No items" description="Create the first record to begin." />);
    expect(screen.getByText("No items")).toBeInTheDocument();
    expect(screen.getByText("Create the first record to begin.")).toBeInTheDocument();
  });

  it("formats byte sizes accurately", () => {
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(2 * 1024 * 1024)).toBe("2.00 MB");
  });
});
