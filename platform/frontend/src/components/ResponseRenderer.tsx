import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useConfig } from '../hooks/useConfig';
import { unwrapLangChainJson } from '../lib/formatContent';

interface Props {
  content: string;
}

export function ResponseRenderer({ content }: Props) {
  const config = useConfig();
  const text = unwrapLangChainJson(content);

  if (config.features.markdownResponse) {
    return (
      <div className="prose prose-sm max-w-none text-gray-800">
        <Markdown remarkPlugins={[remarkGfm]}>{text}</Markdown>
      </div>
    );
  }

  return <p className="text-sm text-gray-800 whitespace-pre-wrap">{text}</p>;
}
