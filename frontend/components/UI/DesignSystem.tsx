"use client";

import React from "react";
import { Search, ChevronDown, CheckCircle, AlertTriangle, ShieldAlert, Info } from "lucide-react";

// 1. REUSABLE BUTTON COMPONENT
interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger" | "success" | "warning";
  size?: "sm" | "md" | "lg";
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = "primary",
  size = "md",
  className = "",
  ...props
}) => {
  const baseStyle = "inline-flex items-center justify-center font-semibold rounded-eoc-md transition-all focus:outline-none focus:ring-2 focus:ring-offset-2";
  
  const variants = {
    primary: "bg-eoc-blue text-white hover:bg-eoc-blue/90 focus:ring-eoc-blue/50",
    secondary: "bg-white text-eoc-gray-700 border border-eoc-gray-200 hover:bg-eoc-gray-50 focus:ring-eoc-gray-300",
    danger: "bg-eoc-red text-white hover:bg-eoc-red/90 focus:ring-eoc-red/50",
    success: "bg-eoc-green text-white hover:bg-eoc-green/90 focus:ring-eoc-green/50",
    warning: "bg-eoc-amber text-white hover:bg-eoc-amber/90 focus:ring-eoc-amber/50",
  };

  const sizes = {
    sm: "px-2.5 py-1.5 text-xs",
    md: "px-4 py-2 text-sm",
    lg: "px-5 py-2.5 text-base",
  };

  return (
    <button
      className={`${baseStyle} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
};

// 2. REUSABLE CARD COMPONENT
interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  activeBorder?: boolean;
}

export const Card: React.FC<CardProps> = ({
  children,
  activeBorder = false,
  className = "",
  ...props
}) => {
  return (
    <div
      className={`bg-white border border-eoc-gray-200 shadow-eoc-sm rounded-eoc-lg p-4 ${
        activeBorder ? "border-l-4 border-l-eoc-blue" : ""
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  );
};

// 3. REUSABLE INPUT COMPONENT
interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input: React.FC<InputProps> = ({
  label,
  error,
  className = "",
  ...props
}) => {
  return (
    <div className="flex flex-col gap-1 w-full">
      {label && (
        <label className="text-xs font-semibold text-eoc-gray-600 uppercase tracking-wider">
          {label}
        </label>
      )}
      <input
        className={`px-3 py-2 bg-white border border-eoc-gray-200 rounded-eoc-md text-sm text-eoc-gray-800 placeholder-eoc-gray-400 focus:outline-none focus:border-eoc-blue focus:ring-1 focus:ring-eoc-blue transition-all ${
          error ? "border-eoc-red focus:ring-eoc-red focus:border-eoc-red" : ""
        } ${className}`}
        {...props}
      />
      {error && (
        <span className="text-[10px] font-semibold text-eoc-red uppercase tracking-wider">
          {error}
        </span>
      )}
    </div>
  );
};

// 4. REUSABLE BADGE COMPONENT
interface BadgeProps {
  children: React.ReactNode;
  variant?: "info" | "success" | "warning" | "danger" | "neutral";
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = "neutral",
}) => {
  const styles = {
    neutral: "bg-eoc-gray-100 text-eoc-gray-700 border-eoc-gray-200",
    info: "bg-blue-50 text-eoc-blue border-eoc-blue/20",
    success: "bg-green-50 text-eoc-green border-eoc-green/20",
    warning: "bg-amber-50 text-eoc-amber border-eoc-amber/20",
    danger: "bg-red-50 text-eoc-red border-eoc-red/20",
  };

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${styles[variant]}`}>
      {children}
    </span>
  );
};

// 5. REUSABLE TABLE COMPONENT
interface TableProps {
  headers: string[];
  children: React.ReactNode;
}

export const Table: React.FC<TableProps> = ({ headers, children }) => {
  return (
    <div className="w-full overflow-hidden border border-eoc-gray-200 rounded-eoc-lg shadow-eoc-sm">
      <table className="min-w-full divide-y divide-eoc-gray-200 text-left">
        <thead className="bg-eoc-gray-50">
          <tr>
            {headers.map((h, idx) => (
              <th
                key={idx}
                className="px-4 py-2.5 text-[10px] font-bold text-eoc-gray-500 uppercase tracking-wider font-mono"
              >
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-eoc-gray-100 text-xs text-eoc-gray-700 font-medium">
          {children}
        </tbody>
      </table>
    </div>
  );
};

// 6. REUSABLE STATUS CHIP COMPONENT
interface StatusChipProps {
  status: "CONFIRMED" | "LIKELY_TRUE" | "UNVERIFIED" | "CONFLICTING" | "LIKELY_FALSE";
}

export const StatusChip: React.FC<StatusChipProps> = ({ status }) => {
  const configs = {
    CONFIRMED: { label: "Confirmed", style: "bg-[#2E7D32] text-white" },
    LIKELY_TRUE: { label: "Likely True", style: "bg-green-50 text-[#2E7D32] border-[#2E7D32]/20" },
    UNVERIFIED: { label: "Unverified", style: "bg-slate-100 text-slate-600 border-slate-200" },
    CONFLICTING: { label: "Conflicting", style: "bg-amber-50 text-[#ED6C02] border-[#ED6C02]/20" },
    LIKELY_FALSE: { label: "Likely False", style: "bg-[#D32F2F] text-white" },
  };

  const current = configs[status] || configs.UNVERIFIED;

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-widest border border-transparent ${current.style}`}>
      {current.label}
    </span>
  );
};

// 7. REUSABLE PROGRESS BAR COMPONENT
interface ProgressBarProps {
  value: number; // 0 to 100
  variant?: "primary" | "success" | "warning" | "danger";
}

export const ProgressBar: React.FC<ProgressBarProps> = ({
  value,
  variant = "primary",
}) => {
  const colors = {
    primary: "bg-eoc-blue",
    success: "bg-eoc-green",
    warning: "bg-eoc-amber",
    danger: "bg-eoc-red",
  };

  return (
    <div className="w-full h-2 bg-eoc-gray-100 border border-eoc-gray-200/50 rounded-full overflow-hidden p-[1px]">
      <div
        className={`h-full rounded-full transition-all duration-300 ${colors[variant]}`}
        style={{ width: `${Math.min(100, Math.max(0, value))}%` }}
      />
    </div>
  );
};

// 8. REUSABLE METRIC CARD COMPONENT
interface MetricCardProps {
  label: string;
  value: string | number;
  subtext?: string;
  trend?: {
    value: number; // e.g. +4.2 or -1.5
    direction: "up" | "down";
  };
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  subtext,
  trend,
}) => {
  return (
    <Card activeBorder className="flex flex-col gap-1 w-full min-w-[140px]">
      <span className="text-[10px] font-bold text-eoc-gray-400 uppercase tracking-wider font-mono">
        {label}
      </span>
      <span className="text-2xl font-extrabold text-eoc-gray-800 tracking-tight leading-none">
        {value}
      </span>
      {(subtext || trend) && (
        <div className="flex items-center gap-1.5 mt-1 text-[10px] font-semibold text-eoc-gray-500">
          {trend && (
            <span
              className={
                trend.direction === "up" ? "text-eoc-red" : "text-eoc-green"
              }
            >
              {trend.value > 0 ? `+${trend.value}` : trend.value}%
            </span>
          )}
          {subtext && <span>{subtext}</span>}
        </div>
      )}
    </Card>
  );
};

// 9. PANEL COMPONENT
interface PanelProps extends React.HTMLAttributes<HTMLDivElement> {
  title?: string;
  subtitle?: string;
  action?: React.ReactNode;
}

export const Panel: React.FC<PanelProps> = ({
  children,
  title,
  subtitle,
  action,
  className = "",
  ...props
}) => {
  return (
    <div className={`bg-white border border-eoc-gray-200 rounded-eoc-lg shadow-eoc-sm overflow-hidden ${className}`} {...props}>
      {(title || subtitle || action) && (
        <div className="bg-eoc-gray-50 px-4 py-3 border-b border-eoc-gray-200 flex justify-between items-center">
          <div className="flex flex-col">
            {title && <h3 className="text-xs font-bold text-eoc-gray-800 uppercase tracking-wider">{title}</h3>}
            {subtitle && <span className="text-[10px] text-eoc-gray-400 font-semibold">{subtitle}</span>}
          </div>
          {action && <div>{action}</div>}
        </div>
      )}
      <div className="p-4">{children}</div>
    </div>
  );
};

// 10. SECTION HEADER COMPONENT
interface SectionHeaderProps {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}

export const SectionHeader: React.FC<SectionHeaderProps> = ({
  title,
  subtitle,
  action,
}) => {
  return (
    <div className="w-full flex justify-between items-center py-2 border-b border-eoc-gray-100">
      <div className="flex flex-col gap-0.5">
        <h2 className="text-sm font-extrabold text-eoc-gray-800 uppercase tracking-wider">{title}</h2>
        {subtitle && <p className="text-[11px] text-eoc-gray-400 font-semibold">{subtitle}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
};

// 11. STATUS BADGE COMPONENT
interface StatusBadgeProps {
  status: "LOW_RISK" | "MEDIUM_RISK" | "HIGH_RISK" | "CRITICAL";
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const configs = {
    LOW_RISK: { label: "Low Risk", style: "bg-green-50 text-[#2E7D32] border-[#2E7D32]/25" },
    MEDIUM_RISK: { label: "Medium Risk", style: "bg-amber-50 text-[#ED6C02] border-[#ED6C02]/25" },
    HIGH_RISK: { label: "High Risk", style: "bg-red-50 text-[#D32F2F] border-[#D32F2F]/25" },
    CRITICAL: { label: "Critical", style: "bg-[#D32F2F] text-white border-[#D32F2F]" },
  };

  const current = configs[status] || configs.LOW_RISK;

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[9px] font-bold uppercase tracking-wider border ${current.style}`}>
      {current.label}
    </span>
  );
};

// 12. ALERT BANNER COMPONENT
interface AlertBannerProps {
  message: string;
  description?: string;
  variant?: "info" | "warning" | "error" | "success";
  onClose?: () => void;
}

export const AlertBanner: React.FC<AlertBannerProps> = ({
  message,
  description,
  variant = "info",
  onClose,
}) => {
  const styles = {
    info: { bg: "bg-blue-50 border-blue-200", text: "text-eoc-blue", icon: <Info className="w-4 h-4 text-eoc-blue" /> },
    warning: { bg: "bg-amber-50 border-amber-200", text: "text-eoc-amber", icon: <AlertTriangle className="w-4 h-4 text-eoc-amber" /> },
    error: { bg: "bg-red-50 border-red-200", text: "text-eoc-red", icon: <ShieldAlert className="w-4 h-4 text-eoc-red" /> },
    success: { bg: "bg-green-50 border-green-200", text: "text-eoc-green", icon: <CheckCircle className="w-4 h-4 text-eoc-green" /> },
  };

  const current = styles[variant];

  return (
    <div className={`w-full p-4 border rounded-eoc-lg flex gap-3 items-start relative ${current.bg}`}>
      <div className="shrink-0 mt-0.5">{current.icon}</div>
      <div className="flex-1 flex flex-col gap-0.5">
        <span className={`text-xs font-bold ${current.text}`}>{message}</span>
        {description && <span className="text-[10px] text-eoc-gray-500 font-medium">{description}</span>}
      </div>
      {onClose && (
        <button onClick={onClose} className="absolute right-3 top-3 text-slate-400 hover:text-slate-600">
          &times;
        </button>
      )}
    </div>
  );
};

// 13. SEARCH BOX COMPONENT
interface SearchBoxProps extends React.InputHTMLAttributes<HTMLInputElement> {
  onSearch?: (value: string) => void;
}

export const SearchBox: React.FC<SearchBoxProps> = ({
  onSearch,
  className = "",
  ...props
}) => {
  return (
    <div className="relative w-full">
      <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-eoc-gray-400" />
      <input
        type="text"
        className={`w-full pl-9 pr-4 py-2 bg-white border border-eoc-gray-200 rounded-eoc-md text-xs text-eoc-gray-800 placeholder-eoc-gray-400 focus:outline-none focus:border-eoc-blue focus:ring-1 focus:ring-eoc-blue transition-all ${className}`}
        onChange={(e) => onSearch && onSearch(e.target.value)}
        {...props}
      />
    </div>
  );
};

// 14. FILTER DROPDOWN COMPONENT
interface FilterDropdownProps {
  options: { value: string; label: string }[];
  selectedValue: string;
  onChange: (value: string) => void;
  placeholder?: string;
}

export const FilterDropdown: React.FC<FilterDropdownProps> = ({
  options,
  selectedValue,
  onChange,
  placeholder = "Select filter...",
}) => {
  return (
    <div className="relative inline-block w-full">
      <select
        value={selectedValue}
        onChange={(e) => onChange(e.target.value)}
        className="w-full bg-white border border-eoc-gray-200 rounded-eoc-md pl-3 pr-8 py-2 text-xs text-eoc-gray-700 font-semibold focus:outline-none focus:border-eoc-blue transition-all appearance-none cursor-pointer"
      >
        <option value="" disabled>{placeholder}</option>
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-eoc-gray-400 pointer-events-none" />
    </div>
  );
};

// 15. SIDEBAR ITEM COMPONENT
interface SidebarItemProps {
  label: string;
  active?: boolean;
  onClick?: () => void;
  icon?: React.ReactNode;
}

export const SidebarItem: React.FC<SidebarItemProps> = ({
  label,
  active = false,
  onClick,
  icon,
}) => {
  return (
    <button
      onClick={onClick}
      className={`w-full flex items-center gap-3 px-4 py-2.5 text-xs font-bold uppercase tracking-wider rounded-eoc-md transition-all ${
        active 
          ? "bg-eoc-blue/10 text-eoc-blue border-l-4 border-l-eoc-blue" 
          : "text-eoc-gray-600 hover:bg-eoc-gray-50"
      }`}
    >
      {icon && <div className="shrink-0">{icon}</div>}
      {label}
    </button>
  );
};

// 16. TOP NAVIGATION COMPONENT
interface TopNavigationProps {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}

export const TopNavigation: React.FC<TopNavigationProps> = ({
  title,
  subtitle,
  actions,
}) => {
  return (
    <header className="w-full h-16 bg-white border-b border-eoc-gray-200 px-6 flex justify-between items-center shadow-eoc-sm shrink-0">
      <div className="flex flex-col gap-0.5">
        <h1 className="text-sm font-bold text-eoc-gray-800 uppercase tracking-widest leading-none">{title}</h1>
        {subtitle && <span className="text-[10px] text-eoc-gray-400 font-semibold uppercase font-mono">{subtitle}</span>}
      </div>
      {actions && <div className="flex items-center gap-3">{actions}</div>}
    </header>
  );
};

// 17. TIMELINE CARD COMPONENT
interface TimelineCardProps {
  date: string;
  title: string;
  description: string;
  status?: string;
  active?: boolean;
  onClick?: () => void;
}

export const TimelineCard: React.FC<TimelineCardProps> = ({
  date,
  title,
  description,
  status,
  active = false,
  onClick,
}) => {
  return (
    <div
      onClick={onClick}
      className={`p-4 border rounded-eoc-lg bg-white shadow-eoc-sm flex flex-col gap-2 transition-all cursor-pointer hover:border-slate-300 ${
        active ? "border-eoc-blue ring-1 ring-eoc-blue" : "border-eoc-gray-200"
      }`}
    >
      <div className="flex justify-between items-center">
        <span className="text-[10px] font-bold text-eoc-gray-400 font-mono">{date}</span>
        {status && <Badge variant="neutral">{status}</Badge>}
      </div>
      <h4 className="text-xs font-bold text-eoc-gray-800 leading-tight">{title}</h4>
      <p className="text-[11px] text-eoc-gray-500 leading-normal">{description}</p>
    </div>
  );
};

// 18. COUNTRY BADGE COMPONENT
interface CountryBadgeProps {
  code: string;
  name: string;
}

export const CountryBadge: React.FC<CountryBadgeProps> = ({ code, name }) => {
  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-50 border border-slate-200 text-xs font-bold text-slate-700 font-mono">
      <span className="text-[10px] font-semibold text-slate-400 uppercase">{code}</span>
      <span>{name}</span>
    </span>
  );
};

// 19. DISEASE SEVERITY BADGE COMPONENT
interface DiseaseSeverityBadgeProps {
  severity: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
}

export const DiseaseSeverityBadge: React.FC<DiseaseSeverityBadgeProps> = ({ severity }) => {
  const configs = {
    LOW: { style: "bg-green-50 text-eoc-green border-eoc-green/20" },
    MEDIUM: { style: "bg-amber-50 text-eoc-amber border-eoc-amber/20" },
    HIGH: { style: "bg-red-50 text-eoc-red border-eoc-red/20" },
    CRITICAL: { style: "bg-red-100 text-eoc-red border-eoc-red/40 font-black animate-pulse" },
  };

  const current = configs[severity] || configs.LOW;

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider border ${current.style}`}>
      {severity}
    </span>
  );
};

// 20. VERIFICATION BADGE COMPONENT
interface VerificationBadgeProps {
  status: "CONFIRMED" | "LIKELY_TRUE" | "UNVERIFIED" | "CONFLICTING" | "LIKELY_FALSE";
}

export const VerificationBadge: React.FC<VerificationBadgeProps> = ({ status }) => {
  const configs = {
    CONFIRMED: { label: "Confirmed", style: "bg-green-50 text-[#2E7D32] border-[#2E7D32]/25" },
    LIKELY_TRUE: { label: "Likely True", style: "bg-green-50/70 text-[#2E7D32]/80 border-[#2E7D32]/15" },
    UNVERIFIED: { label: "Unverified", style: "bg-slate-50 text-slate-500 border-slate-200" },
    CONFLICTING: { label: "Conflicting Evidence", style: "bg-amber-50 text-[#ED6C02] border-[#ED6C02]/25" },
    LIKELY_FALSE: { label: "Likely False", style: "bg-red-50 text-[#D32F2F] border-[#D32F2F]/25" },
  };

  const current = configs[status] || configs.UNVERIFIED;

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[9px] font-extrabold uppercase tracking-wide border ${current.style}`}>
      {current.label}
    </span>
  );
};
