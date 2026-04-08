import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Loader2, Brain, Zap, Eye, CheckCircle, AlertCircle, ChevronDown, ChevronUp, Target, Wrench, MessageSquareText } from 'lucide-react';

interface ReActEvent {
  type: 'start' | 'routing' | 'iteration_start' | 'thought' | 'action' | 'observation' | 'answer' | 'error';
  content?: string;
  content_full?: string;
  tool?: string;
  input?: any;
  iteration?: number;
  max_iterations?: number;
  agent?: string;
  profile?: any;
  is_error?: boolean;
  message?: string;
  total_steps?: number;
}

interface StreamingReActDisplayProps {
  events: ReActEvent[];
  isComplete: boolean;
}

/**
 * Live streaming display — steps are ALWAYS expanded while streaming.
 * Once complete, this component is replaced by ReActTraceDisplay on the message.
 */
export const StreamingReActDisplay = ({ events, isComplete }: StreamingReActDisplayProps) => {
  // Group events by iteration
  const iterations = events.reduce((acc, event) => {
    if (event.iteration) {
      if (!acc[event.iteration]) {
        acc[event.iteration] = [];
      }
      acc[event.iteration].push(event);
    }
    return acc;
  }, {} as Record<number, ReActEvent[]>);

  const routingEvent = events.find(e => e.type === 'routing');
  const errorEvent = events.find(e => e.type === 'error');

  return (
    <div className="space-y-3">
      {/* Agent Routing */}
      {routingEvent && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center gap-3 p-3 bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-950/30 dark:to-indigo-950/30 border border-blue-200 dark:border-blue-800 rounded-lg"
        >
          <div className="flex-shrink-0 w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
            <Brain className="w-4 h-4 text-white" />
          </div>
          <div>
            <div className="font-medium text-sm text-blue-900 dark:text-blue-100 flex items-center gap-1">
              <Target className="w-3.5 h-3.5" /> {routingEvent.profile?.display_name || routingEvent.agent}
            </div>
            <div className="text-xs text-blue-700 dark:text-blue-300">
              {routingEvent.profile?.description}
            </div>
          </div>
        </motion.div>
      )}

      {/* ReAct Iterations — ALWAYS EXPANDED while streaming */}
      <AnimatePresence>
        {Object.entries(iterations).map(([iterNum, iterEvents]) => {
          const iteration = parseInt(iterNum);
          const thought = iterEvents.find(e => e.type === 'thought');
          const action = iterEvents.find(e => e.type === 'action');
          const observation = iterEvents.find(e => e.type === 'observation');

          return (
            <motion.div
              key={iteration}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: iteration * 0.05 }}
              className="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden"
            >
              {/* Step Header */}
              <div className="flex items-center gap-3 p-3 bg-gray-50 dark:bg-gray-800/50">
                <div className="flex-shrink-0 w-7 h-7 bg-purple-500 rounded-full flex items-center justify-center text-white font-bold text-xs">
                  {iteration}
                </div>
                <span className="font-medium text-sm">Bước {iteration}</span>
                {action && (
                  <span className="text-xs bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300 px-2 py-0.5 rounded-full">
                    {action.tool}
                  </span>
                )}
                {observation && !observation.is_error && (
                  <CheckCircle className="w-4 h-4 text-green-500 ml-auto" />
                )}
                {observation?.is_error && (
                  <AlertCircle className="w-4 h-4 text-red-500 ml-auto" />
                )}
              </div>

              {/* Step Content — Always visible */}
              <div className="p-3 space-y-2">
                {/* Thought */}
                {thought && (
                  <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex gap-2">
                    <div className="flex-shrink-0 w-6 h-6 bg-yellow-100 dark:bg-yellow-900/30 rounded flex items-center justify-center">
                      <Brain className="w-3 h-3 text-yellow-600 dark:text-yellow-400" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-[10px] font-semibold text-yellow-700 dark:text-yellow-400 uppercase mb-0.5 flex items-center gap-1">
                        <MessageSquareText className="w-3 h-3" /> Suy nghĩ
                      </div>
                      <div className="text-xs text-gray-700 dark:text-gray-300 bg-yellow-50 dark:bg-yellow-900/10 p-2 rounded border border-yellow-200 dark:border-yellow-800">
                        {thought.content}
                      </div>
                    </div>
                  </motion.div>
                )}

                {/* Action */}
                {action && (
                  <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.05 }} className="flex gap-2">
                    <div className="flex-shrink-0 w-6 h-6 bg-green-100 dark:bg-green-900/30 rounded flex items-center justify-center">
                      <Zap className="w-3 h-3 text-green-600 dark:text-green-400" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-[10px] font-semibold text-green-700 dark:text-green-400 uppercase mb-0.5 flex items-center gap-1">
                        <Zap className="w-3 h-3" /> Hành động
                      </div>
                      <div className="text-xs bg-green-50 dark:bg-green-900/10 p-2 rounded border border-green-200 dark:border-green-800">
                        <div className="font-medium text-green-900 dark:text-green-100 flex items-center gap-1">
                          <Wrench className="w-3 h-3" /> {action.tool}
                        </div>
                        {action.input && (
                          <pre className="text-[10px] text-gray-600 dark:text-gray-400 mt-1 overflow-x-auto">
                            {JSON.stringify(action.input, null, 2)}
                          </pre>
                        )}
                      </div>
                    </div>
                  </motion.div>
                )}

                {/* Observation */}
                {observation && (
                  <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }} className="flex gap-2">
                    <div className={`flex-shrink-0 w-6 h-6 rounded flex items-center justify-center ${observation.is_error ? 'bg-red-100 dark:bg-red-900/30' : 'bg-blue-100 dark:bg-blue-900/30'
                      }`}>
                      <Eye className={`w-3 h-3 ${observation.is_error ? 'text-red-600 dark:text-red-400' : 'text-blue-600 dark:text-blue-400'}`} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className={`text-[10px] font-semibold uppercase mb-0.5 ${observation.is_error ? 'text-red-700 dark:text-red-400' : 'text-blue-700 dark:text-blue-400'
                        }`}>
                        <span className="inline-flex items-center gap-1"><Eye className="w-3 h-3" /> Kết quả</span>
                      </div>
                      <div className={`text-xs p-2 rounded border ${observation.is_error
                          ? 'bg-red-50 dark:bg-red-900/10 border-red-200 dark:border-red-800 text-red-700 dark:text-red-300'
                          : 'bg-blue-50 dark:bg-blue-900/10 border-blue-200 dark:border-blue-800 text-gray-700 dark:text-gray-300'
                        }`}>
                        <pre className="whitespace-pre-wrap text-[10px] font-mono max-h-40 overflow-y-auto">
                          {observation.content}
                        </pre>
                      </div>
                    </div>
                  </motion.div>
                )}
              </div>
            </motion.div>
          );
        })}
      </AnimatePresence>

      {/* Error */}
      {errorEvent && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg"
        >
          <div className="flex items-center gap-2 text-red-700 dark:text-red-300 text-sm">
            <AlertCircle className="w-4 h-4" />
            <span className="font-medium">Lỗi: {errorEvent.message}</span>
          </div>
        </motion.div>
      )}

      {/* Loading Indicator */}
      {!isComplete && !errorEvent && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex items-center gap-2 text-gray-500 dark:text-gray-400"
        >
          <Loader2 className="w-4 h-4 animate-spin" />
          <span className="text-sm">Agent đang xử lý...</span>
        </motion.div>
      )}
    </div>
  );
};

/* ============================================================================
 * ReActTraceDisplay — Shows trace in a COLLAPSIBLE panel on finished messages
 * ============================================================================ */

export interface ReActTrace {
  routingAgent?: string;
  routingDescription?: string;
  steps: Array<{
    iteration: number;
    thought?: string;
    action?: string;
    actionInput?: any;
    observation?: string;
    observationError?: boolean;
  }>;
  totalSteps: number;
}

interface ReActTraceDisplayProps {
  trace: ReActTrace;
}

/**
 * Compact collapsible trace viewer shown on completed messages.
 * Click the brain icon to expand/collapse the reasoning steps.
 */
export const ReActTraceDisplay = ({ trace }: ReActTraceDisplayProps) => {
  const [isExpanded, setIsExpanded] = useState(false);

  if (!trace || trace.steps.length === 0) return null;

  return (
    <div className="mt-3">
      {/* Toggle Button */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-full transition-all duration-200
          bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300
          hover:bg-purple-200 dark:hover:bg-purple-900/50 hover:shadow-sm
          border border-purple-200 dark:border-purple-700"
      >
        <Brain className="w-3.5 h-3.5" />
        Quá trình suy luận ({trace.totalSteps} bước)
        {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
      </button>

      {/* Collapsible Trace Content */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="overflow-hidden"
          >
            <div className="mt-2 space-y-2 pl-2 border-l-2 border-purple-200 dark:border-purple-700">
              {/* Routing */}
              {trace.routingAgent && (
                <div className="flex items-center gap-2 text-xs text-blue-700 dark:text-blue-300 bg-blue-50 dark:bg-blue-900/20 p-2 rounded">
                  <Target className="w-3 h-3" />
                  Định tuyến → {trace.routingAgent}
                  {trace.routingDescription && (
                    <span className="text-blue-500 dark:text-blue-400">({trace.routingDescription})</span>
                  )}
                </div>
              )}

              {/* Steps */}
              {trace.steps.map((step) => (
                <div key={step.iteration} className="space-y-1 text-xs">
                  <div className="flex items-center gap-1.5 font-medium text-purple-700 dark:text-purple-300">
                    <span className="inline-flex w-5 h-5 items-center justify-center bg-purple-500 text-white rounded-full text-[10px] font-bold">
                      {step.iteration}
                    </span>
                    Bước {step.iteration}
                    {step.action && step.action !== 'Final Answer' && (
                      <span className="bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300 px-1.5 py-0.5 rounded text-[10px]">
                        <Wrench className="inline w-3 h-3 mr-1" />{step.action}
                      </span>
                    )}
                  </div>

                  {step.thought && (
                    <div className="ml-6 text-gray-600 dark:text-gray-400 bg-yellow-50 dark:bg-yellow-900/10 p-1.5 rounded border border-yellow-100 dark:border-yellow-800">
                      {step.thought.length > 200 ? step.thought.slice(0, 200) + '...' : step.thought}
                    </div>
                  )}

                  {step.observation && (
                    <div className={`ml-6 p-1.5 rounded border ${step.observationError
                        ? 'bg-red-50 dark:bg-red-900/10 border-red-100 dark:border-red-800 text-red-600 dark:text-red-400'
                        : 'bg-blue-50 dark:bg-blue-900/10 border-blue-100 dark:border-blue-800 text-gray-600 dark:text-gray-400'
                      }`}>
                      <pre className="whitespace-pre-wrap text-[10px] font-mono max-h-32 overflow-y-auto">
                        {step.observation.length > 300 ? step.observation.slice(0, 300) + '...' : step.observation}
                      </pre>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

/**
 * Helper: Convert streaming events array into a persistent ReActTrace object
 */
export function eventsToTrace(events: ReActEvent[]): ReActTrace | null {
  const routingEvent = events.find(e => e.type === 'routing');

  // Group events by iteration
  const iterations = events.reduce((acc, event) => {
    if (event.iteration) {
      if (!acc[event.iteration]) acc[event.iteration] = [];
      acc[event.iteration].push(event);
    }
    return acc;
  }, {} as Record<number, ReActEvent[]>);

  const steps = Object.entries(iterations).map(([iterNum, iterEvents]) => {
    const thought = iterEvents.find(e => e.type === 'thought');
    const action = iterEvents.find(e => e.type === 'action');
    const observation = iterEvents.find(e => e.type === 'observation');

    return {
      iteration: parseInt(iterNum),
      thought: thought?.content,
      action: action?.tool || (iterEvents.find(e => e.type === 'answer') ? 'Final Answer' : undefined),
      actionInput: action?.input,
      observation: observation?.content,
      observationError: observation?.is_error,
    };
  });

  if (steps.length === 0) return null;

  const answerEvent = events.find(e => e.type === 'answer');

  return {
    routingAgent: routingEvent?.profile?.display_name || routingEvent?.agent,
    routingDescription: routingEvent?.profile?.description,
    steps,
    totalSteps: answerEvent?.total_steps || steps.length,
  };
}
