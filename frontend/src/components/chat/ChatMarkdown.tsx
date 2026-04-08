import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { cn } from '@/lib/utils';

interface ChatMarkdownProps {
  content: string;
  variant?: 'user' | 'assistant';
}

/** Xóa các raw template variables mà AI đôi khi leak ra trong response */
function cleanContent(raw: string): string {
  return raw
    // Xóa backtick-wrapped identifiers (snake_case, camelCase, kebab-case, paths, v.v.)
    // Giúp nội dung không bị hiện background xám quá nhiều cho các từ đơn lẻ
    .replace(/`([a-zA-Z0-9_\-\.\/]{1,100})`/g, '$1')
    // Dọn nhiều dòng trống liên tiếp thành tối đa 2
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

export function ChatMarkdown({ content, variant = 'assistant' }: ChatMarkdownProps) {
  const cleaned = variant === 'assistant' ? cleanContent(content) : content;
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      className={cn(
        'prose prose-sm leading-relaxed max-w-none prose-headings:font-semibold prose-headings:text-foreground',
        'prose-p:text-foreground prose-p:my-2 prose-ul:list-disc prose-ol:list-decimal prose-li:marker:text-muted-foreground',
        'prose-strong:text-foreground prose-em:text-foreground prose-blockquote:text-foreground prose-blockquote:border-l-4',
        'prose-blockquote:border-primary/40 prose-blockquote:pl-4 prose-blockquote:italic',
        'prose-code:bg-slate-100 prose-code:text-slate-700 prose-code:rounded prose-code:px-1.5 prose-code:py-0.5 prose-code:text-[13px] prose-code:font-mono prose-code:before:content-none prose-code:after:content-none',
        'prose-pre:bg-slate-800 prose-pre:border prose-pre:border-slate-700 prose-pre:rounded-xl prose-pre:p-4 prose-pre:shadow-sm',
        'prose-hr:border-border',
        variant === 'user' ? 'prose-invert text-primary-foreground' : 'text-foreground'
      )}
      components={{
        a: ({ node, ...props }) => (
          <a
            {...props}
            target="_blank"
            rel="noopener noreferrer"
            className={cn(
              'font-medium underline decoration-dotted underline-offset-4 transition-colors',
              variant === 'user'
                ? 'text-white hover:text-white/80'
                : 'text-primary hover:text-primary/80'
            )}
          />
        ),
        table: ({ node, ...props }) => (
          <div className="my-4 overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
            <table className="w-full text-sm border-collapse" {...props} />
          </div>
        ),
        th: ({ node, ...props }) => (
          <th className="border-b border-slate-200 bg-slate-50/80 px-4 py-3 text-left font-bold text-slate-700" {...props} />
        ),
        td: ({ node, ...props }) => (
          <td className="border-b border-slate-100 px-4 py-3 align-middle text-slate-600" {...props} />
        ),
        code: ({ node, className, children, ...props }: any) => {
          const match = /language-(\w+)/.exec(className || '');
          const isInline = props.inline || !match;
          if (isInline) {
            return (
              <code className="bg-orange-50 text-orange-700 border border-orange-100 rounded-md px-1.5 py-0.5 text-[0.85em] font-mono before:content-none after:content-none" {...props}>
                {children}
              </code>
            );
          }
          return (
            <pre className="bg-slate-800 rounded-xl border border-slate-700 p-4 overflow-x-auto my-4 shadow-md" {...props}>
              <code className={cn(className, "text-slate-50 font-mono text-[13px]")}>{children}</code>
            </pre>
          );
        },
      }}
    >
      {cleaned}
    </ReactMarkdown>
  );
}
