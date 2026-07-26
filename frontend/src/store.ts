import { create } from 'zustand';

interface AppState {
  // Selected entity for cross-panel linking
  selectedEntity: { id: string; type: string; data?: any } | null;
  setSelectedEntity: (entity: { id: string; type: string; data?: any } | null) => void;

  // Selected case
  selectedCase: number | null;
  setSelectedCase: (caseId: number | null) => void;

  // Graph data
  graphData: { nodes: any[]; edges: any[] } | null;
  setGraphData: (data: { nodes: any[]; edges: any[] } | null) => void;

  // Chat messages
  messages: Array<{ role: 'user' | 'assistant'; content: string; data?: any; timestamp: Date }>;
  addMessage: (msg: { role: 'user' | 'assistant'; content: string; data?: any }) => void;
  clearMessages: () => void;

  // Loading states
  isQuerying: boolean;
  setIsQuerying: (v: boolean) => void;

  // Overview stats
  stats: any;
  setStats: (s: any) => void;
}

export const useAppStore = create<AppState>((set) => ({
  selectedEntity: null,
  setSelectedEntity: (entity) => set({ selectedEntity: entity }),

  selectedCase: null,
  setSelectedCase: (caseId) => set({ selectedCase: caseId }),

  graphData: null,
  setGraphData: (data) => set({ graphData: data }),

  messages: [
    {
      role: 'assistant',
      content: 'Welcome to **PRAJNA** - Crime Intelligence OS. Ask me anything about crime data — cases, networks, hotspots, patterns. Try:\n\n- "How many cases by district?"\n- "Show criminal networks"\n- "Find case 100"\n- "Who are the most influential accused?"',
      timestamp: new Date(),
    },
  ],
  addMessage: (msg) =>
    set((state) => ({
      messages: [...state.messages, { ...msg, timestamp: new Date() }],
    })),
  clearMessages: () =>
    set({
      messages: [
        {
          role: 'assistant',
          content: 'Chat cleared. How can I help you?',
          timestamp: new Date(),
        },
      ],
    }),

  isQuerying: false,
  setIsQuerying: (v) => set({ isQuerying: v }),

  stats: null,
  setStats: (s) => set({ stats: s }),
}));
