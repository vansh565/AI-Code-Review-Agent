# """
# AI Code Review Agent with Mistral AI - Main Streamlit Application
# """

# import streamlit as st
# import pandas as pd
# import plotly.express as px
# from datetime import datetime
# import json
# import asyncio
# from typing import Dict, List, Any
# import os

# from dotenv import load_dotenv

# load_dotenv()

# from src.orchestrator import CodeReviewOrchestrator
# from utils.validators import validate_github_url
# from utils.logger import setup_logger

# st.set_page_config(
#     page_title="AI Code Review Agent ",
#     page_icon="🤖",
#     layout="wide",
#     initial_sidebar_state="expanded"
# )

# st.markdown("""
# <style>
#     .stButton > button {
#         width: 100%;
#         background-color: #4CAF50;
#         color: white;
#         font-weight: bold;
#     }
#     .stButton > button:hover {
#         background-color: #45a049;
#     }
#     .high-confidence {
#         background-color: #d4edda;
#         padding: 15px;
#         border-radius: 8px;
#         margin: 10px 0;
#         border-left: 5px solid #28a745;
#     }
#     .medium-confidence {
#         background-color: #fff3cd;
#         padding: 15px;
#         border-radius: 8px;
#         margin: 10px 0;
#         border-left: 5px solid #ffc107;
#     }
#     .low-confidence {
#         background-color: #f8d7da;
#         padding: 15px;
#         border-radius: 8px;
#         margin: 10px 0;
#         border-left: 5px solid #dc3545;
#     }
#     .verify-label {
#         background-color: #ff6b6b;
#         color: white;
#         padding: 3px 10px;
#         border-radius: 15px;
#         font-size: 11px;
#         font-weight: bold;
#         display: inline-block;
#         margin-left: 10px;
#     }
#     .stats-card {
#         background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
#         color: white;
#         padding: 20px;
#         border-radius: 10px;
#         text-align: center;
#         box-shadow: 0 4px 6px rgba(0,0,0,0.1);
#     }
#     .mistral-badge {
#         background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
#         color: #00f2fe;
#         padding: 5px 12px;
#         border-radius: 20px;
#         font-size: 12px;
#         display: inline-block;
#         margin-bottom: 10px;
#     }
#     .severity-critical { border-left-color: #dc3545 !important; }
#     .severity-high { border-left-color: #fd7e14 !important; }
#     .severity-medium { border-left-color: #ffc107 !important; }
#     .severity-low { border-left-color: #28a745 !important; }
# </style>
# """, unsafe_allow_html=True)

# if 'review_results' not in st.session_state:
#     st.session_state.review_results = None
# if 'is_processing' not in st.session_state:
#     st.session_state.is_processing = False
# if 'current_repo' not in st.session_state:
#     st.session_state.current_repo = None

# logger = setup_logger(__name__)
# def render_sidebar() -> Dict[str, Any]:
#     with st.sidebar:
#         st.title("🤖 AI Code Reviewer")
#         st.markdown("---")
        
#         st.subheader("🔑  AI Configuration")
        
#         # Load from environment variable if available
#         default_api_key = os.getenv('MISTRAL_API_KEY', '')
#         # Mask the API key for display
#         masked_key = default_api_key[:8] + "..." + default_api_key[-4:] if len(default_api_key) > 20 else ""
        
#         mistral_key = st.text_input(
#             "Mistral API Key", 
#             type="password", 
#             value=st.session_state.get('mistral_key', default_api_key),
#             help="Get your API key from https://console.mistral.ai. Leave blank to use .env file"
#         )
        
#         # If no key entered but .env has it, use the .env key
#         if not mistral_key and default_api_key:
#             mistral_key = default_api_key
#             st.success(f"✅ Using API key from .env file (ends with ...{default_api_key[-4:]})")
        
#         mistral_model = st.selectbox(
#             "Mistral Model",
#             ["mistral-large-latest", "mistral-medium-latest", "mistral-small-latest", "codestral-latest"],
#             help="Larger models are more capable but slower and more expensive"
#         )
        
#         st.markdown("---")
        
#         st.subheader("  Review Settings")
#         temperature = st.slider("Temperature", 0.0, 1.0, 0.3, help="Lower = more consistent, Higher = more creative")
#         confidence_threshold = st.slider("Confidence Threshold", 0, 100, 50, help="Only show comments above this confidence level")
#         max_files = st.number_input("Max Files to Review", min_value=5, max_value=100, value=50, help="Limit files to control API costs")
        
#         st.markdown("---")
        
#         st.subheader(" Languages to Analyze")
#         languages = st.multiselect("Select languages", ["Python", "JavaScript", "TypeScript", "Go", "Java"], default=["Python", "JavaScript"])
        
#         st.markdown("---")
        
#         st.subheader(" GitHub Integration (Optional)")
        
#         # Load GitHub token from .env
#         default_github_token = os.getenv('GITHUB_TOKEN', '')
#         github_token = st.text_input("GitHub Token", type="password", value=default_github_token if default_github_token else "")
        
#         if default_github_token and not github_token:
#             github_token = default_github_token
#             st.info(" GitHub token loaded from .env file")
        
#         post_pr_comments = st.checkbox("Auto-post to PR", disabled=not github_token)
        
#         st.markdown("---")
#         st.subheader(" Estimated Cost")
#         st.info(f"Per review: ~${0.001 * max_files:.3f} - ${0.003 * max_files:.3f}\nBased on ~2000 tokens/file with Mistral-Large")
        
#         # Show status of API key
#         if mistral_key:
#             st.success(" API Key configured")
#         else:
#             st.error(" Please add API_KEY to .env file or enter above")
        
#         return {
#             'mistral_api_key': mistral_key,
#             'mistral_model': mistral_model,
#             'temperature': temperature,
#             'confidence_threshold': confidence_threshold,
#             'max_files': max_files,
#             'languages': languages,
#             'github_token': github_token,
#             'post_pr_comments': post_pr_comments
#         }
# def render_stats_dashboard(review_results: Dict[str, Any]):
#     st.subheader("📊 Review Statistics")
    
#     comments = review_results.get('comments', [])
#     metadata = review_results.get('metadata', {})
    
#     col1, col2, col3, col4 = st.columns(4)
    
#     with col1:
#         st.markdown(f"""
#         <div class="stats-card">
#             <h3> Files</h3>
#             <h2>{metadata.get('total_files', 0)}</h2>
#         </div>
#         """, unsafe_allow_html=True)
    
#     with col2:
#         st.markdown(f"""
#         <div class="stats-card">
#             <h3> Comments</h3>
#             <h2>{len(comments)}</h2>
#         </div>
#         """, unsafe_allow_html=True)
    
#     with col3:
#         high_conf = sum(1 for c in comments if c.get('confidence', 0) >= 80)
#         st.markdown(f"""
#         <div class="stats-card">
#             <h3> High Confidence</h3>
#             <h2>{high_conf}</h2>
#         </div>
#         """, unsafe_allow_html=True)
    
#     with col4:
#         low_conf = sum(1 for c in comments if c.get('confidence', 0) < 50)
#         st.markdown(f"""
#         <div class="stats-card">
#             <h3> Needs Review</h3>
#             <h2>{low_conf}</h2>
#         </div>
#         """, unsafe_allow_html=True)
    
#     if comments:
#         col1, col2 = st.columns(2)
        
#         with col1:
#             df = pd.DataFrame(comments)
#             fig = px.histogram(df, x='confidence', nbins=20, title='Confidence Score Distribution', labels={'confidence': 'Confidence (%)', 'count': 'Number of Comments'}, color_discrete_sequence=['#667eea'])
#             fig.update_layout(height=350, showlegend=False)
#             fig.add_vline(x=80, line_dash="dash", line_color="green", annotation_text="High")
#             fig.add_vline(x=50, line_dash="dash", line_color="orange", annotation_text="Medium")
#             st.plotly_chart(fig, use_container_width=True)
        
#         with col2:
#             severity_counts = df['severity'].value_counts()
#             fig2 = px.pie(values=severity_counts.values, names=severity_counts.index, title='Issues by Severity', color_discrete_sequence=['#dc3545', '#fd7e14', '#ffc107', '#28a745'])
#             fig2.update_layout(height=350)
#             st.plotly_chart(fig2, use_container_width=True)

# def render_comments(review_results: Dict[str, Any], threshold: int):
#     st.subheader("💬 Review Comments")
#     st.markdown('<div class="mistral-badge">🔍 Powered by Mistral AI</div>', unsafe_allow_html=True)
    
#     col1, col2, col3, col4 = st.columns(4)
    
#     with col1:
#         category_filter = st.multiselect("Category", ["bug_risk", "security", "performance", "style", "documentation", "best_practice"], key="category_filter")
    
#     with col2:
#         severity_filter = st.multiselect("Severity", ["critical", "high", "medium", "low"], key="severity_filter")
    
#     with col3:
#         show_verified_only = st.checkbox("Show Needs Verification Only")
    
#     with col4:
#         sort_by = st.selectbox("Sort by", ["confidence_desc", "confidence_asc", "severity", "file"])
    
#     comments = review_results.get('comments', [])
#     comments = [c for c in comments if c.get('confidence', 0) >= threshold]
    
#     if show_verified_only:
#         comments = [c for c in comments if c.get('confidence', 0) < 50]
    
#     if category_filter:
#         comments = [c for c in comments if c.get('category') in category_filter]
    
#     if severity_filter:
#         comments = [c for c in comments if c.get('severity') in severity_filter]
    
#     if sort_by == "confidence_desc":
#         comments.sort(key=lambda x: x.get('confidence', 0), reverse=True)
#     elif sort_by == "confidence_asc":
#         comments.sort(key=lambda x: x.get('confidence', 0))
#     elif sort_by == "severity":
#         severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
#         comments.sort(key=lambda x: severity_order.get(x.get('severity', 'low'), 4))
#     elif sort_by == "file":
#         comments.sort(key=lambda x: x.get('file', ''))
    
#     if not comments:
#         st.info("No comments match the current filters")
#         return
    
#     for comment in comments:
#         confidence = comment.get('confidence', 0)
        
#         if confidence >= 80:
#             css_class = "high-confidence"
#             verify_badge = ""
#         elif confidence >= 50:
#             css_class = "medium-confidence"
#             verify_badge = ""
#         else:
#             css_class = "low-confidence"
#             verify_badge = '<span class="verify-label">🔍 Verify This</span>'
        
#         severity = comment.get('severity', 'medium')
#         css_class += f" severity-{severity}"
        
#         severity_icons = {'critical': ' CRITICAL', 'high': ' HIGH', 'medium': ' MEDIUM', 'low': ' LOW'}
#         severity_text = severity_icons.get(severity, ' MEDIUM')
        
#         st.markdown(f"""
#         <div class="{css_class}">
#             <div style="display: flex; justify-content: space-between; align-items: center;">
#                 <strong> {comment.get('file', 'Unknown')}</strong>
#                 <span>{severity_text}</span>
#             </div>
#             <div style="margin-top: 5px;">
#                 <span> Line {comment.get('line', 'N/A')}</span>
#                 <span style="margin-left: 15px;"> {comment.get('category', 'general')}</span>
#                 <span style="margin-left: 15px;"> Confidence: {confidence}% {verify_badge}</span>
#             </div>
#             <div style="margin-top: 10px;">
#                 <strong>Issue:</strong> {comment.get('comment', '')}
#             </div>
#             <div style="margin-top: 8px; background-color: rgba(0,0,0,0.05); padding: 8px; border-radius: 5px;">
#                 <strong>Suggestion:</strong> {comment.get('suggestion', '')}
#             </div>
#         </div>
#         """, unsafe_allow_html=True)

# def render_download_options(review_results: Dict[str, Any]):
#     st.subheader(" Export Results")
    
#     col1, col2, col3 = st.columns(3)
    
#     with col1:
#         if st.button(" Download JSON", use_container_width=True):
#             json_str = json.dumps(review_results, indent=2)
#             st.download_button(label="✓ Click to Save", data=json_str, file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", mime="application/json", key="json_download")
    
#     with col2:
#         if st.button(" Download Markdown", use_container_width=True):
#             from src.output_formatter import OutputFormatter
#             formatter = OutputFormatter()
#             markdown = formatter.to_markdown(review_results)
#             st.download_button(label="✓ Click to Save", data=markdown, file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md", mime="text/markdown", key="md_download")
    
#     with col3:
#         if st.button(" Download CSV", use_container_width=True):
#             df = pd.DataFrame(review_results.get('comments', []))
#             csv = df.to_csv(index=False)
#             st.download_button(label="✓ Click to Save", data=csv, file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv", mime="text/csv", key="csv_download")

# async def run_review(repo_url: str, config: Dict[str, Any]):
#     try:
#         if not config.get('mistral_api_key'):
#             st.error(" Please provide a Mistral API key in the sidebar")
#             return None
        
#         orchestrator = CodeReviewOrchestrator(config)
        
#         progress_bar = st.progress(0)
#         status_text = st.empty()
        
#         status_text.text(" Step 1/4: Cloning repository...")
#         progress_bar.progress(10)
        
#         repo_path = await orchestrator.clone_repository(repo_url)
        
#         status_text.text(" Step 2/4: Parsing code with AST...")
#         progress_bar.progress(30)
        
#         parsed_files = await orchestrator.parse_files(repo_path, config.get('languages', ['Python']))
        
#         if not parsed_files:
#             st.warning("No supported files found in the repository")
#             return None
        
#         status_text.text(f" Step 3/4: Reviewing {len(parsed_files)} files with Mistral AI...")
#         progress_bar.progress(50)
        
#         review_comments = await orchestrator.review_files(parsed_files)
        
#         status_text.text(" Step 4/4: Formatting results...")
#         progress_bar.progress(80)
        
#         formatted_results = await orchestrator.format_output(review_comments)
        
#         progress_bar.progress(100)
#         status_text.text(" Review complete!")
        
#         return formatted_results
    
#     except Exception as e:
#         st.error(f"Error during review: {str(e)}")
#         logger.error(f"Review failed: {e}")
#         return None

# def main():
#     st.title("🤖 AI Code Review Agent")
#     st.markdown("*Autonomous code review with confidence scoring using Mistral AI*")
#     st.markdown("---")
    
#     config = render_sidebar()
    
#     col1, col2 = st.columns([3, 1])
    
#     with col1:
#         repo_url = st.text_input("GitHub Repository URL", placeholder="https://github.com/username/repository", help="Enter the URL of a public GitHub repository")
    
#     with col2:
#         start_review = st.button(" Start Review", disabled=st.session_state.is_processing, use_container_width=True)
    
#     if repo_url and not validate_github_url(repo_url):
#         st.warning("Please enter a valid GitHub repository URL (e.g., https://github.com/username/repo)")
#         return
    
#     if start_review and repo_url:
#         if not config['mistral_api_key']:
#             st.error("Please provide a Mistral API key in the sidebar")
#             return
        
#         st.session_state.is_processing = True
        
#         results = asyncio.run(run_review(repo_url, config))
        
#         if results:
#             st.session_state.review_results = results
#             st.session_state.current_repo = repo_url
#             st.success(" Review completed successfully!")
#             st.balloons()
        
#         st.session_state.is_processing = False
    
#     if st.session_state.review_results:
#         render_stats_dashboard(st.session_state.review_results)
#         st.markdown("---")
#         render_comments(st.session_state.review_results, config['confidence_threshold'])
#         st.markdown("---")
#         render_download_options(st.session_state.review_results)
    
#     st.markdown("---")
#     st.markdown("<div style='text-align: center;'>Built with  using Streamlit &  AI | <a href='https://github.com/yourusername/ai-code-review-agent'>GitHub Repository</a></div>", unsafe_allow_html=True)

# if __name__ == "__main__":
#     main()
"""
AI Code Review Agent with Mistral AI & Google Gemini - Main Streamlit Application
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
import json
import asyncio
from typing import Dict, List, Any
import os

from dotenv import load_dotenv

load_dotenv()

from src.orchestrator import CodeReviewOrchestrator
from utils.validators import validate_github_url
from utils.logger import setup_logger

# Page configuration
st.set_page_config(
    page_title="AI Code Review Agent - Mistral & Gemini",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stButton > button {
        width: 100%;
        background-color: #4CAF50;
        color: white;
        font-weight: bold;
    }
    .stButton > button:hover {
        background-color: #45a049;
    }
    .high-confidence {
        background-color: #d4edda;
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
        border-left: 5px solid #28a745;
    }
    .medium-confidence {
        background-color: #fff3cd;
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
        border-left: 5px solid #ffc107;
    }
    .low-confidence {
        background-color: #f8d7da;
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
        border-left: 5px solid #dc3545;
    }
    .verify-label {
        background-color: #ff6b6b;
        color: white;
        padding: 3px 10px;
        border-radius: 15px;
        font-size: 11px;
        font-weight: bold;
        display: inline-block;
        margin-left: 10px;
    }
    .stats-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .ai-badge {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        color: #00f2fe;
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 12px;
        display: inline-block;
        margin-bottom: 10px;
    }
    .severity-critical { border-left-color: #dc3545 !important; }
    .severity-high { border-left-color: #fd7e14 !important; }
    .severity-medium { border-left-color: #ffc107 !important; }
    .severity-low { border-left-color: #28a745 !important; }
    .mistral-badge {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        color: #00f2fe;
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 12px;
        display: inline-block;
    }
    .gemini-badge {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        color: #00f2fe;
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 12px;
        display: inline-block;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'review_results' not in st.session_state:
    st.session_state.review_results = None
if 'is_processing' not in st.session_state:
    st.session_state.is_processing = False
if 'current_repo' not in st.session_state:
    st.session_state.current_repo = None

logger = setup_logger(__name__)

def render_sidebar() -> Dict[str, Any]:
    """Render sidebar with configuration options for both AI providers"""
    with st.sidebar:
        st.title(" AI Code Reviewer")
        st.markdown("---")
        
        # AI Provider Selection
        st.subheader(" Select AI Provider")
        
        ai_provider = st.radio(
            "Choose AI Model",
            ["Mistral AI", "Google Gemini"],
            help="Mistral: Fast and efficient | Gemini: Google's powerful model",
            horizontal=True
        )
        
        # Convert to lowercase for internal use
        ai_provider_key = "mistral" if ai_provider == "Mistral AI" else "gemini"
        
        st.markdown("---")
        
        st.subheader(" API Configuration")
        
        # Mistral Configuration
        if ai_provider == "Mistral AI":
            default_api_key = os.getenv('MISTRAL_API_KEY', '')
            api_key = st.text_input(
                "Mistral API Key", 
                type="password", 
                value=st.session_state.get('mistral_key', default_api_key),
                help="Get your API key from https://console.mistral.ai"
            )
            
            if not api_key and default_api_key:
                api_key = default_api_key
                st.success(f"Using Mistral API key from .env file")
            elif api_key:
                st.session_state['mistral_key'] = api_key
            
            model = st.selectbox(
                "Mistral Model",
                ["mistral-large-latest", "mistral-medium-latest", "mistral-small-latest", "codestral-latest"],
                help="Larger models are more capable but slower",
                index=0
            )
            
            api_key_configured = bool(api_key)
            provider_display = "Mistral AI"
            
        # Gemini Configuration
        else:
            default_api_key = os.getenv('GEMINI_API_KEY', '')
            api_key = st.text_input(
                "Gemini API Key", 
                type="password", 
                value=st.session_state.get('gemini_key', default_api_key),
                help="Get your API key from https://aistudio.google.com/app/apikey"
            )
            
            if not api_key and default_api_key:
                api_key = default_api_key
                st.success(f" Using Gemini API key from .env file")
            elif api_key:
                st.session_state['gemini_key'] = api_key
            
            model = st.selectbox(
                "Gemini Model",
                ["gemini-pro", "gemini-1.5-pro", "gemini-1.5-flash","gemini-3-flash-preview"],
                help="Gemini Pro: Balanced | 1.5 Pro: Most capable",
                index=0
            )
            
            api_key_configured = bool(api_key)
            provider_display = "Google Gemini"
        
        st.markdown("---")
        
        # Review Settings
        st.subheader(" Review Settings")
        temperature = st.slider(
            "Temperature", 
            0.0, 1.0, 0.3, 
            help="Lower = more consistent, Higher = more creative"
        )
        confidence_threshold = st.slider(
            "Confidence Threshold", 
            0, 100, 50, 
            help="Only show comments above this confidence level"
        )
        max_files = st.number_input(
            "Max Files to Review", 
            min_value=5, 
            max_value=100, 
            value=50, 
            help="Limit files to control API costs"
        )
        
        st.markdown("---")
        
        # Language Selection
        st.subheader(" Languages to Analyze")
        languages = st.multiselect(
            "Select languages", 
            ["Python", "JavaScript", "TypeScript", "Go", "Java"], 
            default=["Python", "JavaScript"]
        )
        
        st.markdown("---")
        
        # GitHub Integration
        st.subheader(" GitHub Integration (Optional)")
        
        default_github_token = os.getenv('GITHUB_TOKEN', '')
        github_token = st.text_input(
            "GitHub Token", 
            type="password", 
            value=default_github_token if default_github_token else ""
        )
        
        if default_github_token and not github_token:
            github_token = default_github_token
            st.info(" GitHub token loaded from .env file")
        
        pr_number = st.number_input("Pull Request Number (optional)", min_value=1, value=1, step=1)
        post_pr_comments = st.checkbox("Auto-post to PR", disabled=not github_token)
        
        st.markdown("---")
        
        # Cost Estimation
        st.subheader(" Estimated Cost")
        
        if ai_provider == "Mistral AI":
            cost_per_file = 0.002
            st.info(f"**Mistral AI Pricing:**\n~${cost_per_file * max_files:.3f} for {max_files} files\n(Approx ${cost_per_file:.3f}/file)")
        else:
            st.info(f"**Google Gemini Pricing:**\nFree tier available!\nPro: ~${0.0005 * max_files:.3f} for {max_files} files\nFlash: Even lower cost")
        
        # Show status
        st.markdown("---")
        if api_key_configured:
            st.success(f" {provider_display} API Key configured")
        else:
            st.error(f" Please add {ai_provider.upper().replace(' ', '_')}_API_KEY to .env file or enter above")
        
        return {
            'ai_provider': ai_provider_key,
            'provider_display': provider_display,
            'api_key': api_key,
            'model': model,
            'temperature': temperature,
            'confidence_threshold': confidence_threshold,
            'max_files': max_files,
            'languages': languages,
            'github_token': github_token,
            'pr_number': pr_number,
            'post_pr_comments': post_pr_comments,
            'api_configured': api_key_configured
        }

def render_stats_dashboard(review_results: Dict[str, Any]):
    """Render statistics dashboard"""
    st.subheader(" Review Statistics")
    
    comments = review_results.get('comments', [])
    metadata = review_results.get('metadata', {})
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="stats-card">
            <h3> Files</h3>
            <h2>{metadata.get('total_files', 0)}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="stats-card">
            <h3> Comments</h3>
            <h2>{len(comments)}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        high_conf = sum(1 for c in comments if c.get('confidence', 0) >= 80)
        st.markdown(f"""
        <div class="stats-card">
            <h3> High Confidence</h3>
            <h2>{high_conf}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        low_conf = sum(1 for c in comments if c.get('confidence', 0) < 50)
        st.markdown(f"""
        <div class="stats-card">
            <h3> Needs Review</h3>
            <h2>{low_conf}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    if comments:
        col1, col2 = st.columns(2)
        
        with col1:
            df = pd.DataFrame(comments)
            fig = px.histogram(
                df, x='confidence', nbins=20, 
                title='Confidence Score Distribution',
                labels={'confidence': 'Confidence (%)', 'count': 'Number of Comments'},
                color_discrete_sequence=['#667eea']
            )
            fig.update_layout(height=350, showlegend=False)
            fig.add_vline(x=80, line_dash="dash", line_color="green", annotation_text="High")
            fig.add_vline(x=50, line_dash="dash", line_color="orange", annotation_text="Medium")
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            severity_counts = df['severity'].value_counts()
            fig2 = px.pie(
                values=severity_counts.values, 
                names=severity_counts.index, 
                title='Issues by Severity',
                color_discrete_sequence=['#dc3545', '#fd7e14', '#ffc107', '#28a745']
            )
            fig2.update_layout(height=350)
            st.plotly_chart(fig2, use_container_width=True)

def render_comments(review_results: Dict[str, Any], threshold: int, ai_provider: str):
    """Render comments with confidence-based styling"""
    st.subheader(" Review Comments")
    
    # Show AI provider badge
    if ai_provider == "mistral":
        st.markdown('<div class="mistral-badge">🔍 Powered by Mistral AI</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="gemini-badge">🔍 Powered by Google Gemini</div>', unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        category_filter = st.multiselect(
            "Category",
            ["bug_risk", "security", "performance", "style", "documentation", "best_practice"],
            key="category_filter"
        )
    
    with col2:
        severity_filter = st.multiselect(
            "Severity",
            ["critical", "high", "medium", "low"],
            key="severity_filter"
        )
    
    with col3:
        show_verified_only = st.checkbox("Show Needs Verification Only")
    
    with col4:
        sort_by = st.selectbox("Sort by", ["confidence_desc", "confidence_asc", "severity", "file"])
    
    comments = review_results.get('comments', [])
    comments = [c for c in comments if c.get('confidence', 0) >= threshold]
    
    if show_verified_only:
        comments = [c for c in comments if c.get('confidence', 0) < 50]
    
    if category_filter:
        comments = [c for c in comments if c.get('category') in category_filter]
    
    if severity_filter:
        comments = [c for c in comments if c.get('severity') in severity_filter]
    
    if sort_by == "confidence_desc":
        comments.sort(key=lambda x: x.get('confidence', 0), reverse=True)
    elif sort_by == "confidence_asc":
        comments.sort(key=lambda x: x.get('confidence', 0))
    elif sort_by == "severity":
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        comments.sort(key=lambda x: severity_order.get(x.get('severity', 'low'), 4))
    elif sort_by == "file":
        comments.sort(key=lambda x: x.get('file', ''))
    
    if not comments:
        st.info("No comments match the current filters")
        return
    
    for comment in comments:
        confidence = comment.get('confidence', 0)
        
        if confidence >= 80:
            css_class = "high-confidence"
            verify_badge = ""
        elif confidence >= 50:
            css_class = "medium-confidence"
            verify_badge = ""
        else:
            css_class = "low-confidence"
            verify_badge = '<span class="verify-label">🔍 Verify This</span>'
        
        severity = comment.get('severity', 'medium')
        css_class += f" severity-{severity}"
        
        severity_icons = {
            'critical': ' CRITICAL',
            'high': ' HIGH',
            'medium': 'MEDIUM',
            'low': ' LOW'
        }
        severity_text = severity_icons.get(severity, ' MEDIUM')
        
        st.markdown(f"""
        <div class="{css_class}">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <strong> {comment.get('file', 'Unknown')}</strong>
                <span>{severity_text}</span>
            </div>
            <div style="margin-top: 5px;">
                <span> Line {comment.get('line', 'N/A')}</span>
                <span style="margin-left: 15px;"> {comment.get('category', 'general')}</span>
                <span style="margin-left: 15px;"> Confidence: {confidence}% {verify_badge}</span>
            </div>
            <div style="margin-top: 10px;">
                <strong>Issue:</strong> {comment.get('comment', '')}
            </div>
            <div style="margin-top: 8px; background-color: rgba(0,0,0,0.05); padding: 8px; border-radius: 5px;">
                <strong> Suggestion:</strong> {comment.get('suggestion', '')}
            </div>
        </div>
        """, unsafe_allow_html=True)

def render_download_options(review_results: Dict[str, Any]):
    """Render download buttons"""
    st.subheader(" Export Results")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button(" Download JSON", use_container_width=True):
            json_str = json.dumps(review_results, indent=2)
            st.download_button(
                label="✓ Click to Save",
                data=json_str,
                file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                key="json_download"
            )
    
    with col2:
        if st.button(" Download Markdown", use_container_width=True):
            from src.output_formatter import OutputFormatter
            formatter = OutputFormatter()
            markdown = formatter.to_markdown(review_results)
            st.download_button(
                label="✓ Click to Save",
                data=markdown,
                file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                key="md_download"
            )
    
    with col3:
        if st.button(" Download CSV", use_container_width=True):
            df = pd.DataFrame(review_results.get('comments', []))
            csv = df.to_csv(index=False)
            st.download_button(
                label="✓ Click to Save",
                data=csv,
                file_name=f"code_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                key="csv_download"
            )

async def run_review(repo_url: str, config: Dict[str, Any]):
    """Run the code review process"""
    orchestrator = None
    try:
        # Check for appropriate API key
        if config.get('ai_provider') == 'mistral':
            if not config.get('api_key'):
                st.error(" Please provide a Mistral API key in the sidebar")
                return None
        else:
            if not config.get('api_key'):
                st.error(" Please provide a Gemini API key in the sidebar")
                return None
        
        # Prepare config for orchestrator
        orchestrator_config = {
            'mistral_api_key': config['api_key'] if config['ai_provider'] == 'mistral' else None,
            'gemini_api_key': config['api_key'] if config['ai_provider'] == 'gemini' else None,
            'ai_provider': config['ai_provider'],
            'mistral_model': config['model'] if config['ai_provider'] == 'mistral' else None,
            'gemini_model': config['model'] if config['ai_provider'] == 'gemini' else None,
            'temperature': config['temperature'],
            'max_files': config['max_files'],
            'languages': config['languages'],
            'github_token': config.get('github_token'),
            'post_pr_comments': config.get('post_pr_comments')
        }
        
        orchestrator = CodeReviewOrchestrator(orchestrator_config)
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Step 1: Clone repository
        status_text.text(" Step 1/4: Cloning repository...")
        progress_bar.progress(10)
        
        repo_path = await orchestrator.clone_repository(repo_url)
        
        # Step 2: Parse files
        status_text.text(" Step 2/4: Parsing code with AST...")
        progress_bar.progress(30)
        
        parsed_files = await orchestrator.parse_files(repo_path, config['languages'])
        
        if not parsed_files:
            st.warning("No supported files found in the repository")
            return None
        
        # Step 3: Review with AI
        provider_name = "Mistral AI" if config['ai_provider'] == 'mistral' else "Google Gemini"
        status_text.text(f" Step 3/4: Reviewing {len(parsed_files)} files with {provider_name}...")
        progress_bar.progress(50)
        
        review_comments = await orchestrator.review_files(parsed_files)
        
        # Step 4: Format output
        status_text.text(" Step 4/4: Formatting results...")
        progress_bar.progress(80)
        
        formatted_results = await orchestrator.format_output(review_comments)
        
        # Post to GitHub if requested
        if config.get('post_pr_comments') and config.get('github_token'):
            status_text.text(" Posting to GitHub PR...")
            await orchestrator.post_to_github(repo_url, config.get('pr_number', 1), formatted_results)
        
        progress_bar.progress(100)
        status_text.text(" Review complete!")
        
        return formatted_results
    
    except Exception as e:
        st.error(f"Error during review: {str(e)}")
        logger.error(f"Review failed: {e}")
        return None
    
    finally:
        # Always cleanup
        if orchestrator:
            try:
                orchestrator.cleanup()
                logger.info("Cleanup completed")
            except Exception as cleanup_error:
                logger.warning(f"Cleanup error: {cleanup_error}")
def main():
    """Main application entry point"""
    st.title(" AI Code Review Agent")
    st.markdown("*Autonomous code review with confidence scoring using Mistral AI & Google Gemini*")
    st.markdown("---")
    
    # Render sidebar and get config
    config = render_sidebar()
    
    # Main content area
    col1, col2 = st.columns([3, 1])
    
    with col1:
        repo_url = st.text_input(
            "GitHub Repository URL",
            placeholder="https://github.com/username/repository",
            help="Enter the URL of a public GitHub repository"
        )
    
    with col2:
        start_review = st.button(
            " Start Review",
            disabled=st.session_state.is_processing or not config['api_configured'],
            use_container_width=True
        )
    
    # Validate URL
    if repo_url and not validate_github_url(repo_url):
        st.warning(" Please enter a valid GitHub repository URL (e.g., https://github.com/username/repo)")
        return
    
    # Process review
    if start_review and repo_url:
        if not config['api_configured']:
            st.error(f" Please provide a {config['provider_display']} API key in the sidebar")
            return
        
        st.session_state.is_processing = True
        
        # Run review
        results = asyncio.run(run_review(repo_url, config))
        
        if results:
            st.session_state.review_results = results
            st.session_state.current_repo = repo_url
            st.success(f" Review completed successfully using {config['provider_display']}!")
            st.balloons()
        
        st.session_state.is_processing = False
    
    # Display results if available
    if st.session_state.review_results:
        # Stats dashboard
        render_stats_dashboard(st.session_state.review_results)
        
        st.markdown("---")
        
        # Comments section
        render_comments(
            st.session_state.review_results, 
            config['confidence_threshold'],
            config['ai_provider']
        )
        
        st.markdown("---")
        
        # Download options
        render_download_options(st.session_state.review_results)
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center;'>"
        "Built with  using Streamlit | "
        "<a href='https://mistral.ai'>Mistral AI</a> & "
        "<a href='https://gemini.google.com'>Google Gemini</a> | "
        "<a href='https://github.com/yourusername/ai-code-review-agent'>GitHub Repository</a>"
        "</div>",
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()