function openSubTab(tabName) {
    // Hide loading message
    document.querySelector('.loading-message').style.display = 'none';

    // Deactivate all sub-tab buttons
    const subTabButtons = document.querySelectorAll('.sub-tab-button');
    subTabButtons.forEach(button => {
        button.classList.remove('active');
    });

    // Activate the clicked sub-tab button
    const clickedButton = document.querySelector(`.sub-tab-button[onclick="openSubTab('${tabName}')"]`);
    clickedButton.classList.add('active');

    // Load content for the selected sub-tab
    const subTabContent = document.getElementById('subTabContent');
    if (tabName === 'vehicleWise') {
        subTabContent.innerHTML = '<h2>Vehicle Wise Content</h2><p>This is the content for the vehicle wise sub-tab.</p>';
    } else if (tabName === 'componentsWise') {
        subTabContent.innerHTML = '<h2>Components Wise Content</h2><p>This is the content for the components wise sub-tab.</p>';
    } else if (tabName === 'vehicleAndComponentsWise') {
        subTabContent.innerHTML = '<h2>Vehicle Wise X Component Wise Content</h2><p>This is the content for the vehicle wise X component wise sub-tab.</p>';
    }
}

// Initially, open the first sub-tab
openSubTab('vehicleWise');