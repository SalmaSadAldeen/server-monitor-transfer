import {
  ArcElement,
  CategoryScale,
  Chart,
  DoughnutController,
  Filler,
  LineController,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from "chart.js";

Chart.register(
  ArcElement,
  CategoryScale,
  DoughnutController,
  Filler,
  LineController,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
);

export const palettes = {
  dark: {
    incoming: "#6cc7b8",
    outgoing: "#e6a56a",
    account: "#a7a2ee",
    grid: "rgba(154, 163, 178, 0.14)",
    text: "#9aa3b2",
    track: "#2e3440",
  },
  light: {
    incoming: "#24786e",
    outgoing: "#a85d1f",
    account: "#625cbd",
    grid: "rgba(93, 104, 120, 0.14)",
    text: "#5d6878",
    track: "#e6eaf1",
  },
};

Chart.defaults.font.family = "'Instrument Sans Variable', system-ui, sans-serif";
