import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Search, Globe, Shield, Download, Play, Activity, Database, AlertCircle } from 'lucide-react';

interface Channel {
  name: string;
  url: string;
  group_title?: string;
  logo?: string;
  latency_ms?: number;
  last_checked?: string;
  source?: string;
}

interface Stats {
  total_channels: number;
  valid_channels: number;
  last_update?: string;
}

const API_BASE = 'http://localhost:8000/api';

function App() {
  const [keyword, setKeyword] = useState('');
  const [channels, setChannels] = useState<Channel[]>([]);
  const [stats, setStats] = useState<Stats>({ total_channels: 0, valid_channels: 0 });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [sourceFilter, setSourceFilter] = useState<string>('all');

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const res = await axios.get(`${API_BASE}/stats`);
      setStats(res.data);
    } catch (err) {
      console.error('Failed to fetch stats');
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!keyword) return;

    setLoading(true);
    setError('');
    try {
      const res = await axios.get(`${API_BASE}/search`, { params: { q: keyword } });
      let filteredChannels = res.data;
      
      // Apply source filter if selected
      if (sourceFilter !== 'all') {
        filteredChannels = filteredChannels.filter((c: Channel) => c.source === sourceFilter);
      }
      
      setChannels(filteredChannels);
      if (filteredChannels.length === 0) {
        setError('No channels found.');
      }
    } catch (err) {
      setError('Search failed. Is the backend running?');
    } finally {
      setLoading(false);
    }
  };

  const handleExport = () => {
    window.open(`${API_BASE}/export?q=${keyword}`, '_blank');
  };

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div className="flex items-center space-x-2">
            <Activity className="h-8 w-8 text-blue-600" />
            <h1 className="text-xl font-bold tracking-tight">IPTV-Tools Dashboard</h1>
          </div>
          <div className="flex space-x-4">
            <div className="bg-blue-50 px-3 py-1 rounded-full text-sm font-medium text-blue-700 flex items-center">
              <Database className="h-4 w-4 mr-1" />
              {stats.total_channels} Total
            </div>
            <div className="bg-green-50 px-3 py-1 rounded-full text-sm font-medium text-green-700 flex items-center">
              <Shield className="h-4 w-4 mr-1" />
              {stats.valid_channels} Validated
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Search Bar */}
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-8">
          <form onSubmit={handleSearch} className="flex flex-col md:flex-row space-y-4 md:space-y-0 md:space-x-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
              <input
                type="text"
                value={keyword}
                onChange={(e) => setKeyword(e.target.value)}
                placeholder="Search for channels (e.g. F1, News, Sports...)"
                className="w-full pl-10 pr-4 py-3 bg-gray-50 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all outline-none"
              />
            </div>
            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all outline-none text-gray-700"
            >
              <option value="all">All Sources</option>
              <option value="github">GitHub</option>
              <option value="iptv-org">IPTV-org</option>
              <option value="web-search">Web Search</option>
            </select>
            <button
              type="submit"
              disabled={loading}
              className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3 rounded-lg font-semibold transition-colors flex items-center justify-center disabled:opacity-50"
            >
              {loading ? 'Searching...' : 'Search'}
            </button>
            <button
              type="button"
              onClick={handleExport}
              disabled={channels.length === 0}
              className="border border-gray-200 hover:bg-gray-50 px-4 py-3 rounded-lg transition-colors flex items-center justify-center disabled:opacity-50"
            >
              <Download className="h-5 w-5 text-gray-600" />
            </button>
          </form>
        </div>

        {/* Results */}
        {error && (
          <div className="bg-red-50 border border-red-100 text-red-700 p-4 rounded-lg flex items-center mb-8">
            <AlertCircle className="h-5 w-5 mr-2" />
            {error}
          </div>
        )}

        {channels.length > 0 && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead className="bg-gray-50 border-b border-gray-200">
                  <tr>
                    <th className="px-6 py-4 text-sm font-semibold text-gray-600">Channel Name</th>
                    <th className="px-6 py-4 text-sm font-semibold text-gray-600">Group</th>
                    <th className="px-6 py-4 text-sm font-semibold text-gray-600">Source</th>
                    <th className="px-6 py-4 text-sm font-semibold text-gray-600">Latency</th>
                    <th className="px-6 py-4 text-sm font-semibold text-gray-600 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {channels.map((channel, i) => (
                    <tr key={i} className="hover:bg-gray-50 transition-colors">
                      <td className="px-6 py-4">
                        <div className="flex items-center">
                          <div className="h-8 w-8 bg-gray-100 rounded flex items-center justify-center mr-3 text-gray-400">
                            <Play className="h-4 w-4" />
                          </div>
                          <span className="font-medium">{channel.name}</span>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <span className="px-2 py-1 bg-gray-100 text-xs font-medium rounded text-gray-600 uppercase tracking-wider">
                          {channel.group_title || 'Unknown'}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        {channel.source ? (
                          <span className={`text-xs font-medium px-2 py-1 rounded ${
                            channel.source === 'github' ? 'bg-blue-100 text-blue-700' :
                            channel.source === 'iptv-org' ? 'bg-purple-100 text-purple-700' :
                            'bg-gray-100 text-gray-700'
                          }`}>
                            {channel.source}
                          </span>
                        ) : (
                          <span className="text-sm text-gray-400">Unknown</span>
                        )}
                      </td>
                      <td className="px-6 py-4">
                        {channel.latency_ms ? (
                          <span className={`text-sm font-medium ${channel.latency_ms < 500 ? 'text-green-600' : 'text-yellow-600'}`}>
                            {Math.round(channel.latency_ms)}ms
                          </span>
                        ) : (
                          <span className="text-sm text-gray-400">N/A</span>
                        )}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <button
                          onClick={() => window.open(channel.url, '_blank')}
                          className="text-blue-600 hover:text-blue-800 text-sm font-medium transition-colors"
                        >
                          Open Stream
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {!loading && channels.length === 0 && !error && (
          <div className="text-center py-20">
            <Globe className="h-16 w-16 text-gray-200 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-500">Ready to explore the world of IPTV?</h3>
            <p className="text-gray-400">Search for your favorite channels above.</p>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
