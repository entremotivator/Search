import streamlit as st
import pandas as pd
from io import StringIO

# Page configuration
st.set_page_config(page_title="Blog Search", layout="wide")

# Title
st.title("📝 Blog Search & Viewer")

# File uploader
uploaded_file = st.file_uploader("Upload your CSV file", type=['csv'])

if uploaded_file is not None:
    # Read CSV
    df = pd.read_csv(uploaded_file)
    
    # Sidebar for search options
    st.sidebar.header("🔍 Search Options")
    
    # Keyword search with default values
    keywords_input = st.sidebar.text_input(
        "Enter keywords (comma-separated)", 
        value="hand bag, hopeful handbag"
    )
    keywords = [k.strip().lower() for k in keywords_input.split(',') if k.strip()]
    
    # Search in specific columns
    search_columns = st.sidebar.multiselect(
        "Search in columns",
        options=['title', 'content', 'description', 'tags'],
        default=['title', 'content', 'description', 'tags']
    )
    
    # ID search
    st.sidebar.markdown("---")
    id_search = st.sidebar.text_input("Search by ID (exact match)")
    
    # Filter by category
    if 'category_name' in df.columns:
        categories = ['All'] + sorted(df['category_name'].dropna().unique().tolist())
        selected_category = st.sidebar.selectbox("Filter by Category", categories)
    else:
        selected_category = 'All'
    
    # Apply filters
    filtered_df = df.copy()
    
    # ID filter
    if id_search:
        filtered_df = filtered_df[filtered_df['id'].astype(str) == id_search]
    
    # Category filter
    if selected_category != 'All' and 'category_name' in df.columns:
        filtered_df = filtered_df[filtered_df['category_name'] == selected_category]
    
    # Keyword filter
    if keywords and not id_search:  # Skip keyword search if searching by ID
        def contains_keyword(row):
            for col in search_columns:
                if col in row.index and pd.notna(row[col]):
                    text = str(row[col]).lower()
                    if any(keyword in text for keyword in keywords):
                        return True
            return False
        
        mask = filtered_df.apply(contains_keyword, axis=1)
        filtered_df = filtered_df[mask]
    
    # Display results count
    st.markdown(f"### Found {len(filtered_df)} blog post(s)")
    
    if len(filtered_df) > 0:
        # Sort options
        sort_col = st.selectbox(
            "Sort by",
            options=['posted', 'view', 'title', 'id'],
            index=0
        )
        sort_order = st.radio("Order", ['Descending', 'Ascending'], horizontal=True)
        
        if sort_col in filtered_df.columns:
            filtered_df = filtered_df.sort_values(
                by=sort_col, 
                ascending=(sort_order == 'Ascending')
            )
        
        # Display options
        display_mode = st.radio("Display Mode", ['Cards', 'Table'], horizontal=True)
        
        if display_mode == 'Cards':
            # Card view for each blog post
            for idx, row in filtered_df.iterrows():
                with st.expander(f"📄 {row.get('title', 'Untitled')} (ID: {row.get('id', 'N/A')})"):
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.markdown(f"**Title:** {row.get('title', 'N/A')}")
                        st.markdown(f"**Author:** {row.get('author_name', row.get('author_username', 'N/A'))}")
                        st.markdown(f"**Category:** {row.get('category_name', 'N/A')}")
                        st.markdown(f"**Posted:** {row.get('posted', 'N/A')}")
                        
                        if pd.notna(row.get('description')):
                            st.markdown(f"**Description:** {row['description']}")
                        
                        if pd.notna(row.get('tags')):
                            st.markdown(f"**Tags:** {row['tags']}")
                    
                    with col2:
                        st.metric("Views", row.get('view', 0))
                        st.metric("Shared", row.get('shared', 0))
                        if pd.notna(row.get('thumbnail')):
                            st.image(row['thumbnail'], width=150)
                    
                    # Full content
                    if pd.notna(row.get('content')):
                        st.markdown("---")
                        st.markdown("**Full Content:**")
                        st.markdown(row['content'])
                    
                    # URL if available
                    if pd.notna(row.get('url')):
                        st.markdown(f"🔗 [View Original]({row['url']})")
                    
                    st.markdown("---")
                    
                    # Show all fields button
                    if st.button(f"Show All Fields for ID {row.get('id', idx)}", key=f"show_{idx}"):
                        st.json(row.to_dict())
        
        else:  # Table view
            # Select columns to display
            display_cols = st.multiselect(
                "Select columns to display",
                options=df.columns.tolist(),
                default=['id', 'title', 'author_name', 'category_name', 'posted', 'view']
            )
            
            if display_cols:
                st.dataframe(
                    filtered_df[display_cols],
                    use_container_width=True,
                    hide_index=True
                )
            
            # Download filtered results
            csv = filtered_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Filtered Results as CSV",
                data=csv,
                file_name="filtered_blogs.csv",
                mime="text/csv"
            )
    else:
        st.warning("No blog posts found matching your criteria.")
        st.info("Try adjusting your search keywords or filters.")
    
    # Statistics
    if len(df) > 0:
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 📊 Statistics")
        st.sidebar.metric("Total Posts", len(df))
        st.sidebar.metric("Filtered Posts", len(filtered_df))
        if 'view' in df.columns:
            st.sidebar.metric("Total Views", f"{df['view'].sum():,.0f}")

else:
    st.info("👆 Please upload a CSV file to begin searching blogs.")
    st.markdown("""
    ### Features:
    - 🔍 **Keyword Search**: Search for keywords in title, content, description, and tags
    - 🆔 **ID Search**: Find specific posts by ID
    - 🏷️ **Category Filter**: Filter by blog category
    - 👁️ **Full Content View**: Expand any post to see complete content
    - 📊 **Sorting**: Sort by date, views, title, or ID
    - 📋 **Multiple Views**: Card view or table view
    - 💾 **Export**: Download filtered results
    
    **Default Keywords**: hand bag, hopeful handbag
    """)
