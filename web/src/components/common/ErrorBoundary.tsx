/* React ErrorBoundary preventing single-pane runtime exceptions from blanking the entire Studio UI. */

import React from "react";
import { recordActivity } from "../../design/activityStore";

interface ErrorBoundaryProps {
  label?: string;
  children: React.ReactNode;
}

interface ErrorBoundaryState {
  error: Error | null;
}

export class ErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo): void {
    recordActivity((this.props.label || "工作台") + " · 加载遇到问题，可就地重试");
    console.error(`[ErrorBoundary:${this.props.label || "app"}]`, error, info);
  }

  render(): React.ReactNode {
    if (!this.state.error) return this.props.children;
    return (
      <div
        className="card"
        style={{
          margin: 18,
          padding: 18,
          display: "flex",
          flexDirection: "column",
          gap: 10,
          maxWidth: 540,
        }}
      >
        <strong style={{ fontSize: 15 }}>界面渲染遇到异常（{this.props.label || "应用"}）</strong>
        <div className="muted mono" style={{ fontSize: 12, wordBreak: "break-word" }}>
          {this.state.error.message || "未知渲染错误"}
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => this.setState({ error: null })}
          >
            重试渲染
          </button>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => window.location.reload()}
          >
            刷新页面
          </button>
        </div>
      </div>
    );
  }
}
