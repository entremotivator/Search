import streamlit as st
import pandas as pd
import re
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

# Page configuration
st.set_page_config(
    page_title="Advanced Blog Search & Analytics",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        color: #666;
        font-size: 1.2rem;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .blog-card {
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        background: white;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        transition: transform 0.2s;
    }
    .blog-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 4px 16px rgba(0,0,0,0.15);
    }
    .highlight {
        background-color: #fff59d;
        padding: 2px 4px;
        border-radius: 3px;
    }
    .tag-badge {
        display: inline-block;
        background: #e3f2fd;
        color: #1976d2;
        padding: 4px 12px;
        border-radius: 15px;
        margin: 2px;
        font-size: 0.85rem;
    }
    .author-info {
        display: flex;
        align-items: center;
        gap: 10px;
        margin: 10px 0;
    }
    .stats-box {
        background: #f5f5f5;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'search_history' not in st.session_state:
    st.session_state.search_history = []
if 'favorites' not in st.session_state:
    st.session_state.favorites = []
if 'view_mode' not in st.session_state:
    st.session_state.view_mode = 'Cards'

def highlight_keywords(text, keywords):
    """Highlight keywords in text"""
    if pd.isna(text) or not keywords:
        return str(text) if pd.notna(text) else ""
    
    text = str(text)
    for keyword in keywords:
        pattern = re.compile(re.escape(keyword), re.IGNORECASE)
        text = pattern.sub(lambda m: f'<span class="highlight">{m.group()}</span>', text)
    return text

def format_number(num):
    """Format large numbers with K, M suffixes"""
    try:
        num = float(num)
        if num >= 1000000:
            return f"{num/1000000:.1f}M"
        elif num >= 1000:
            return f"{num/1000:.1f}K"
        else:
            return f"{int(num)}"
    except:
        return "0"

def truncate_text(text, max_length=200):
    """Truncate text to specified length"""
    if pd.isna(text):
        return ""
    text = str(text)
    return text[:max_length] + "..." if len(text) > max_length else text

# Header
st.markdown('<div class="main-header">📚 Advanced Blog Search & Analytics Platform</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Powerful search, filtering, and analytics for your blog content</div>', unsafe_allow_html=True)

# File uploader with better UI
col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    uploaded_file = st.file_uploader("📁 Upload your data file", type=['csv', 'xlsx'], help="Upload a CSV file containing blog posts")

if uploaded_file is not None:
    # Read CSV with caching
    @st.cache_data
    def load_data(file):
        file_extension = file.name.split('.')[-1].lower()
        if file_extension == 'csv':
            return pd.read_csv(file)
        elif file_extension == 'xlsx':
            return pd.read_excel(file, engine='openpyxl')
        else:
            st.error("Unsupported file type.")
            return pd.DataFrame()
    
    try:
        df = load_data(uploaded_file)
        
        # Data validation
        required_cols = ['id', 'title', 'content']
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            st.error(f"❌ Missing required columns: {', '.join(missing_cols)}")
            st.stop()
        
        # Sidebar - Advanced Search Options
        st.sidebar.title("🔍 Advanced Search")
        
        # Search Mode Selection
        search_mode = st.sidebar.radio(
            "Search Mode",
            ["Keyword Search", "ID Search", "Advanced Query"],
            help="Choose your search method"
        )
        
        st.sidebar.markdown("---")
        
        # Initialize filtered dataframe
        filtered_df = df.copy()
        search_applied = False
        keywords = []
        
        # KEYWORD SEARCH MODE
        if search_mode == "Keyword Search":
            st.sidebar.subheader("🔤 Keyword Search")
            
            # Keyword input with default values
            keywords_input = st.sidebar.text_area(
                "Enter keywords (one per line or comma-separated)", 
                value="hand bag\nhopeful handbag",
                height=100,
                help="Enter keywords to search for in blog posts"
            )
            
            # Process keywords
            if keywords_input:
                # Handle both newline and comma separated
                keywords = []
                for line in keywords_input.split('\n'):
                    keywords.extend([k.strip().lower() for k in line.split(',') if k.strip()])
                keywords = list(set(keywords))  # Remove duplicates
            
            # Search columns selection
            available_search_cols = [col for col in ['title', 'content', 'description', 'tags', 'category_name'] if col in df.columns]
            search_columns = st.sidebar.multiselect(
                "🎯 Search in columns",
                options=available_search_cols,
                default=available_search_cols[:4] if len(available_search_cols) >= 4 else available_search_cols,
                help="Select which columns to search in"
            )
            
            # Match mode
            match_mode = st.sidebar.radio(
                "Match Mode",
                ["Any keyword (OR)", "All keywords (AND)"],
                help="Match any keyword or require all keywords"
            )
            
            # Case sensitivity
            case_sensitive = st.sidebar.checkbox("Case sensitive search", value=False)
            
            # Apply keyword search
            if keywords and search_columns:
                def keyword_search(row):
                    matches = []
                    for col in search_columns:
                        if col in row.index and pd.notna(row[col]):
                            text = str(row[col])
                            if not case_sensitive:
                                text = text.lower()
                            
                            for keyword in keywords:
                                search_term = keyword if case_sensitive else keyword.lower()
                                if search_term in text:
                                    matches.append(keyword)
                    
                    if match_mode == "All keywords (AND)":
                        return len(set(matches)) == len(keywords)
                    else:
                        return len(matches) > 0
                
                mask = filtered_df.apply(keyword_search, axis=1)
                filtered_df = filtered_df[mask]
                search_applied = True
        
        # ID SEARCH MODE
        elif search_mode == "ID Search":
            st.sidebar.subheader("🆔 ID Search")
            id_search = st.sidebar.text_input(
                "Enter Post ID",
                placeholder="e.g., 12345",
                help="Search for a specific post by ID"
            )
            
            if id_search:
                filtered_df = filtered_df[filtered_df['id'].astype(str) == id_search]
                search_applied = True
        
        # ADVANCED QUERY MODE
        else:
            st.sidebar.subheader("🎛️ Advanced Query Builder")
            
            # Multiple field searches
            if 'title' in df.columns:
                title_search = st.sidebar.text_input("🏷️ Title contains", placeholder="Enter title keywords")
                if title_search:
                    filtered_df = filtered_df[filtered_df['title'].str.contains(title_search, case=False, na=False)]
                    search_applied = True
            
            if 'author_name' in df.columns:
                author_search = st.sidebar.text_input("✍️ Author name", placeholder="Enter author name")
                if author_search:
                    filtered_df = filtered_df[filtered_df['author_name'].str.contains(author_search, case=False, na=False)]
                    search_applied = True
            
            if 'content' in df.columns:
                content_search = st.sidebar.text_input("📝 Content contains", placeholder="Enter content keywords")
                if content_search:
                    filtered_df = filtered_df[filtered_df['content'].str.contains(content_search, case=False, na=False)]
                    search_applied = True
        
        # Common Filters (available for all modes)
        st.sidebar.markdown("---")
        st.sidebar.subheader("🎚️ Filters")
        
        # Category filter
        if 'category_name' in df.columns:
            categories = ['All'] + sorted(df['category_name'].dropna().unique().tolist())
            selected_category = st.sidebar.selectbox("📁 Category", categories)
            if selected_category != 'All':
                filtered_df = filtered_df[filtered_df['category_name'] == selected_category]
        
        # Author filter
        if 'author_name' in df.columns:
            authors = ['All'] + sorted(df['author_name'].dropna().unique().tolist())
            selected_author = st.sidebar.selectbox("👤 Author", authors)
            if selected_author != 'All':
                filtered_df = filtered_df[filtered_df['author_name'] == selected_author]
        
        # Date range filter
        if 'posted' in df.columns:
            st.sidebar.markdown("📅 **Date Range**")
            try:
                df['posted_dt'] = pd.to_datetime(df['posted'], errors='coerce')
                min_date = df['posted_dt'].min().date()
                max_date = df['posted_dt'].max().date()
                
                date_range = st.sidebar.date_input(
                    "Select date range",
                    value=(min_date, max_date),
                    min_value=min_date,
                    max_value=max_date
                )
                
                if len(date_range) == 2:
                    start_date = pd.to_datetime(date_range[0])
                    end_date = pd.to_datetime(date_range[1])
                    filtered_df = filtered_df[
                        (filtered_df['posted_dt'] >= start_date) & 
                        (filtered_df['posted_dt'] <= end_date)
                    ]
            except Exception as e:
                st.sidebar.warning(f"Could not process 'posted' column as date: {e}")
        
        # Views/Engagement filter
        if 'views' in df.columns:
            st.sidebar.markdown("📈 **Engagement**")
            min_views, max_views = int(df['views'].min()), int(df['views'].max())
            view_range = st.sidebar.slider(
                "Views Range",
                min_value=min_views,
                max_value=max_views,
                value=(min_views, max_views)
            )
            filtered_df = filtered_df[
                (filtered_df['views'] >= view_range[0]) & 
                (filtered_df['views'] <= view_range[1])
            ]
        
        # Display Results
        
        # --- Metrics Row ---
        col_total, col_filtered, col_avg_views = st.columns(3)
        
        with col_total:
            st.markdown(f"""
            <div class="metric-card">
                <h3>Total Posts</h3>
                <h1>{format_number(len(df))}</h1>
            </div>
            """, unsafe_allow_html=True)
            
        with col_filtered:
            st.markdown(f"""
            <div class="metric-card">
                <h3>Filtered Posts</h3>
                <h1>{format_number(len(filtered_df))}</h1>
            </div>
            """, unsafe_allow_html=True)
            
        with col_avg_views:
            avg_views = filtered_df['views'].mean() if 'views' in filtered_df.columns and not filtered_df.empty else 0
            st.markdown(f"""
            <div class="metric-card">
                <h3>Avg. Views (Filtered)</h3>
                <h1>{format_number(avg_views)}</h1>
            </div>
            """, unsafe_allow_html=True)
            
        st.markdown("---")
        
        # --- Analytics Section ---
        st.subheader("📊 Analytics Dashboard")
        
        if not filtered_df.empty:
            
            # 1. Posts by Category
            if 'category_name' in filtered_df.columns:
                category_counts = filtered_df['category_name'].value_counts().reset_index()
                category_counts.columns = ['Category', 'Count']
                
                fig_cat = px.bar(
                    category_counts.head(10), 
                    x='Category', 
                    y='Count', 
                    title='Top 10 Posts by Category',
                    color='Count',
                    color_continuous_scale=px.colors.sequential.Plasma
                )
                st.plotly_chart(fig_cat, use_container_width=True)
            
            # 2. Views by Author
            if 'author_name' in filtered_df.columns and 'views' in filtered_df.columns:
                author_views = filtered_df.groupby('author_name')['views'].sum().sort_values(ascending=False).reset_index()
                author_views.columns = ['Author', 'Total Views']
                
                fig_author = px.pie(
                    author_views.head(5), 
                    values='Total Views', 
                    names='Author', 
                    title='Top 5 Authors by Total Views',
                    hole=.3
                )
                st.plotly_chart(fig_author, use_container_width=True)
                
            # 3. Time Series of Posts
            if 'posted_dt' in filtered_df.columns:
                time_series = filtered_df.set_index('posted_dt').resample('M').size().reset_index()
                time_series.columns = ['Date', 'Posts Count']
                
                fig_time = px.line(
                    time_series, 
                    x='Date', 
                    y='Posts Count', 
                    title='Post Volume Over Time',
                    markers=True
                )
                st.plotly_chart(fig_time, use_container_width=True)
                
        else:
            st.info("No data to display in the analytics dashboard.")
            
        st.markdown("---")
        
        # --- Search Results ---
        st.subheader(f"📝 Search Results ({len(filtered_df)} posts)")
        
        # View Mode and Sorting
        col_view, col_sort, col_order = st.columns([1, 1, 1])
        with col_view:
            st.session_state.view_mode = st.radio(
                "View Mode",
                ['Cards', 'Table'],
                index=0 if st.session_state.view_mode == 'Cards' else 1,
                horizontal=True
            )
        
        sort_options = ['id', 'title', 'posted_dt', 'views']
        with col_sort:
            sort_by = st.selectbox("Sort By", sort_options, index=sort_options.index('views') if 'views' in sort_options else 0)
        with col_order:
            sort_order = st.radio("Order", ['Descending', 'Ascending'], horizontal=True)
            
        # Apply sorting
        ascending = sort_order == 'Ascending'
        if sort_by in filtered_df.columns:
            filtered_df = filtered_df.sort_values(by=sort_by, ascending=ascending, na_position='last')
        
        # Display results based on view mode
        if st.session_state.view_mode == 'Table':
            # Table View
            display_df = filtered_df.copy()
            
            # Apply highlighting for table view
            if search_applied and keywords:
                for col in ['title', 'content']:
                    if col in display_df.columns:
                        display_df[col] = display_df[col].apply(lambda x: highlight_keywords(x, keywords))
            
            # Truncate content for table view
            if 'content' in display_df.columns:
                display_df['content'] = display_df['content'].apply(truncate_text, max_length=100)
            
            # Select columns to display
            cols_to_display = [col for col in ['id', 'title', 'author_name', 'category_name', 'posted', 'views', 'url'] if col in display_df.columns]
            
            st.markdown(display_df[cols_to_display].to_html(escape=False), unsafe_allow_html=True)
            
        else:
            # Card View
            for index, row in filtered_df.iterrows():
                
                # Check if post is a favorite
                is_favorite = row['id'] in st.session_state.favorites
                
                # Card structure
                st.markdown(f"""
                <div class="blog-card">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                        <h4 style="margin-top: 0;">{highlight_keywords(row.get('title', 'No Title'), keywords)}</h4>
                        <span style="font-size: 1.5rem; cursor: pointer;">
                            {'⭐' if is_favorite else '☆'}
                        </span>
                    </div>
                    
                    <div class="author-info">
                        <span style="color: #555;">👤 {row.get('author_name', 'Unknown Author')}</span>
                        <span style="color: #555;">📅 {row.get('posted', 'Unknown Date')}</span>
                    </div>
                    
                    <p>{highlight_keywords(truncate_text(row.get('content', 'No content preview available.')), keywords)}</p>
                    
                    <div style="display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 10px;">
                        <span class="tag-badge">📁 {row.get('category_name', 'Uncategorized')}</span>
                        <span class="tag-badge">#ID: {row.get('id', 'N/A')}</span>
                    </div>
                    
                    <div class="stats-box">
                        <div style="display: flex; justify-content: space-around;">
                            <span>📈 Views: <strong>{format_number(row.get('views', 0))}</strong></span>
                            <span>💬 Comments: <strong>{format_number(row.get('comments', 0))}</strong></span>
                            <span>👍 Likes: <strong>{format_number(row.get('likes', 0))}</strong></span>
                        </div>
                    </div>
                    
                    <div style="text-align: right; margin-top: 10px;">
                        <a href="{row.get('url', '#')}" target="_blank" style="text-decoration: none;">
                            <button style="background-color: #667eea; color: white; border: none; padding: 8px 15px; border-radius: 5px; cursor: pointer;">
                                Read Full Post &rarr;
                            </button>
                        </a>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
    except Exception as e:
        st.error(f"An error occurred while processing the file: {e}")
        st.stop()

else:
    # Initial state when no file is uploaded
    st.info("Please upload a CSV file to begin analysis.")
    
    # Display a sample data structure expectation
    st.subheader("Expected Data Structure")
    sample_data = {
        'id': [101, 102, 103],
        'title': ['First Blog Post', 'Second Blog Post', 'Third Blog Post'],
        'content': ['This is the content of the first post...', 'The second post is about data science...', 'A short post on web development.'],
        'author_name': ['Alice', 'Bob', 'Charlie'],
        'category_name': ['Technology', 'Data Science', 'Web Dev'],
        'posted': ['2023-10-01', '2023-10-05', '2023-10-10'],
        'views': [1500, 2500, 800],
        'comments': [15, 30, 5],
        'likes': [150, 250, 80],
        'url': ['http://example.com/101', 'http://example.com/102', 'http://example.com/103']
    }
    sample_df = pd.DataFrame(sample_data)
    st.dataframe(sample_df)
    
    st.markdown("""
    <p style='font-size: 0.9rem; color: #888;'>
    The application requires at least the <code>id</code>, <code>title</code>, and <code>content</code> columns. 
    Other columns like <code>author_name</code>, <code>category_name</code>, <code>posted</code>, and <code>views</code> 
    are used for advanced filtering and analytics.
    </p>
    """, unsafe_allow_html=True)
