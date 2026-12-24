```{=html}
<% for (const item of items) {
  const isExternal = /^https?:\/\//.test(item.href);
%>
  <a href="<%= item.href %>" class="project-row" data-element-text="<%= item.title %>" data-ui-section="projects listing"<% if (isExternal) { %> target="_blank" rel="noopener noreferrer"<% } %>>
    <h3><%= item.title %><% if (isExternal) { %><span class="external-indicator" aria-hidden="true">↗</span><% } %></h3>
    <% if (item.subtitle) { %><small><%= item.subtitle %></small><% } %>
    <p><%= item.description %></p>
  </a>
<% } %>
```