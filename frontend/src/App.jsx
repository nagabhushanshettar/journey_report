import { useState } from 'react'
import axios from 'axios'

const API_BASE_URL = 'http://localhost:5000/api'

function App() {
  const [journeyFile, setJourneyFile] = useState(null)
  const [rdsFile, setRdsFile] = useState(null)
  const [jobId, setJobId] = useState(null)
  const [status, setStatus] = useState(null)
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [excludeKeywords, setExcludeKeywords] = useState('RMM, MAC, CDS, MAG, Zinio')
  const [headerRow, setHeaderRow] = useState('6')

  const handleFileChange = (e, type) => {
    const file = e.target.files[0]
    if (type === 'journey') {
      setJourneyFile(file)
    } else {
      setRdsFile(file)
    }
    setError(null)
  }

  const handleUpload = async () => {
    if (!journeyFile || !rdsFile) {
      setError('Please select both Journey and RDS files')
      return
    }

    setLoading(true)
    setError(null)

    const formData = new FormData()
    formData.append('journey_file', journeyFile)
    formData.append('rds_file', rdsFile)

    try {
      const response = await axios.post(`${API_BASE_URL}/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      })

      setJobId(response.data.job_id)
      setStatus('uploaded')
      setLoading(false)
    } catch (err) {
      setError(err.response?.data?.error || 'Upload failed')
      setLoading(false)
    }
  }

  const handleProcess = async () => {
    if (!jobId) {
      setError('Please upload files first')
      return
    }

    setLoading(true)
    setError(null)
    setStatus('processing')

    const config = {
      exclude_keywords: excludeKeywords.split(',').map(k => k.trim()).filter(k => k),
      header_row: parseInt(headerRow) || 6
    }

    try {
      const response = await axios.post(`${API_BASE_URL}/process/${jobId}`, config)
      
      setStatus('completed')
      setResults(response.data.results)
      setLoading(false)
    } catch (err) {
      setError(err.response?.data?.error || 'Processing failed')
      setStatus('failed')
      setLoading(false)
    }
  }

  const handleDownload = async (fileType) => {
    try {
      const response = await axios.get(`${API_BASE_URL}/download/${jobId}/${fileType}`, {
        responseType: 'blob'
      })

      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      
      const filename = response.headers['content-disposition']
        ?.split('filename=')[1]
        ?.replace(/"/g, '') || `${fileType}.xlsx`
      
      link.setAttribute('download', filename)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (err) {
      setError(err.response?.data?.error || 'Download failed')
    }
  }

  const handleReset = () => {
    setJourneyFile(null)
    setRdsFile(null)
    setJobId(null)
    setStatus(null)
    setResults(null)
    setError(null)
    setLoading(false)
  }

  return (
    <div className="app">
      <div className="header">
        <h1>📊 Report Processor</h1>
        <p>Journey & RDS Analytics - Automated Data Processing</p>
      </div>

      <div className="container">
        <div className="upload-section">
          <h2>📁 Upload Files</h2>
          
          <div className="file-input-group">
            <label htmlFor="journey-file">Journey File (Excel)</label>
            <input
              id="journey-file"
              type="file"
              accept=".xlsx,.xls"
              onChange={(e) => handleFileChange(e, 'journey')}
              className="file-input"
              disabled={loading || status === 'processing'}
            />
            {journeyFile && <div className="file-name">✓ {journeyFile.name}</div>}
          </div>

          <div className="file-input-group">
            <label htmlFor="rds-file">RDS File (CSV or Excel)</label>
            <input
              id="rds-file"
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={(e) => handleFileChange(e, 'rds')}
              className="file-input"
              disabled={loading || status === 'processing'}
            />
            {rdsFile && <div className="file-name">✓ {rdsFile.name}</div>}
          </div>

          <div className="config-section">
            <h3>⚙️ Configuration</h3>
            
            <label>
              Exclude Keywords (comma-separated):
              <input
                type="text"
                value={excludeKeywords}
                onChange={(e) => setExcludeKeywords(e.target.value)}
                className="config-input"
                placeholder="RMM, MAC, CDS, MAG, Zinio"
                disabled={loading || status === 'processing'}
              />
              <div className="config-help">
                Rows containing these keywords in Email Content Name will be removed
              </div>
            </label>

            <label>
              Header Row (0-indexed):
              <input
                type="number"
                value={headerRow}
                onChange={(e) => setHeaderRow(e.target.value)}
                className="config-input"
                placeholder="6"
                min="0"
                disabled={loading || status === 'processing'}
              />
              <div className="config-help">
                Row number where headers start (0 = first row, 6 = seventh row)
              </div>
            </label>
          </div>

          <div className="button-group">
            <button
              onClick={handleUpload}
              disabled={!journeyFile || !rdsFile || loading || status === 'processing'}
              className="btn btn-primary"
            >
              {loading && !status ? (
                <>
                  <span className="loading-spinner"></span> Uploading...
                </>
              ) : (
                '📤 Upload Files'
              )}
            </button>

            <button
              onClick={handleProcess}
              disabled={!jobId || status === 'processing' || status === 'completed' || loading}
              className="btn btn-primary"
            >
              {status === 'processing' ? (
                <>
                  <span className="loading-spinner"></span> Processing...
                </>
              ) : (
                '⚡ Process Files'
              )}
            </button>

            <button
              onClick={handleReset}
              disabled={loading || status === 'processing'}
              className="btn btn-secondary"
            >
              🔄 Reset
            </button>
          </div>
        </div>

        {status && (
          <div className="status-section">
            <h3>Status</h3>
            <span className={`status-badge status-${status}`}>
              {status === 'uploaded' && '✓ Files Uploaded'}
              {status === 'processing' && '⏳ Processing...'}
              {status === 'completed' && '✅ Completed'}
              {status === 'failed' && '❌ Failed'}
            </span>
          </div>
        )}

        {results && (
          <div className="results-section">
            <h3>📈 Results</h3>
            
            <div className="results-grid">
              <div className="result-card">
                <h4>Total Rows</h4>
                <div className="value">{results.step4?.total_rows || 0}</div>
              </div>
              
              <div className="result-card">
                <h4>Matched Rows</h4>
                <div className="value">{results.step4?.matched_rows || 0}</div>
              </div>
              
              <div className="result-card">
                <h4>Match Rate</h4>
                <div className="value">{results.step4?.match_rate || '0%'}</div>
              </div>
              
              <div className="result-card">
                <h4>Total Sales</h4>
                <div className="value">${results.step4?.total_sales?.toFixed(2) || '0.00'}</div>
              </div>
              
              <div className="result-card">
                <h4>Total Quantity</h4>
                <div className="value">{results.step4?.total_quantity || 0}</div>
              </div>
              
              <div className="result-card">
                <h4>Rows Removed</h4>
                <div className="value">{results.step1?.removed_rows || 0}</div>
              </div>
            </div>

            {results.step4?.sample_matches && results.step4.sample_matches.length > 0 && (
              <div className="sample-matches">
                <h4>Sample Matches:</h4>
                {results.step4.sample_matches.map((match, idx) => (
                  <div key={idx} className="match-item">
                    <strong>{match.campaign}</strong> → {match.email_name}...
                  </div>
                ))}
              </div>
            )}

            <div className="download-section">
              <h3>💾 Download Files</h3>
              <div className="download-grid">
                <button onClick={() => handleDownload('cleaned')} className="download-btn">
                  📄 Journey Cleaned
                </button>
                <button onClick={() => handleDownload('journey_pivot')} className="download-btn">
                  📊 Journey Pivot
                </button>
                <button onClick={() => handleDownload('rds_pivot')} className="download-btn">
                  📊 RDS Pivot
                </button>
                <button onClick={() => handleDownload('final')} className="download-btn">
                  ⭐ Final Merged CSV
                </button>
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="error-message">
            <strong>Error:</strong> {error}
          </div>
        )}
      </div>
    </div>
  )
}

export default App

