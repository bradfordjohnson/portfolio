```{=html}
<% for (const item of items) { %>
  <a href="<%= item.href %>" class="project-row" data-element-text="<%= item.title %>" data-ui-section="projects listing">
    <h3><%= item.title %></h3>
    <% if (item.subtitle) { %><small><%= item.subtitle %></small><% } %>
    <p><%= item.description %></p>
  </a>
<% } %>
```